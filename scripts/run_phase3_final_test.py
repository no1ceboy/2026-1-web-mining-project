"""Apply the authorized Phase 3 lock once, after a separate Validation approval."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import torch

from phase3_inputs import (
    DATASET, MANIFEST, OUTPUT, ROOT, EASE, RP3Beta, WeightedHistory, content_lightgcn_runs,
    prepare_content, prepare_ranking_inputs,
)
from models.fusion_reranker import Candidates, FeatureScaler, feature_names, fit_ranker, predict_ranker, user_normalize
from models.opinion_representation import CUTOFFS, target_review_ids
from models.opinion_validation import ValidationFusion
from run_phase1_cf_experiments import scores_mean, sha256
from run_phase3_validation import source_hash
from webmining.evaluation import evaluate_ranker, load_ranking_split, read_json


def fit_validation_reranker(locked, feature_path):
    """Fit only from the frozen labeled Validation artifact, independent of all Test files."""
    if sha256(feature_path) != locked["validation_features_sha256"]:
        raise ValueError("Validation training features differ from the approved lock")
    table = Candidates(**torch.load(feature_path, map_location="cpu", weights_only=True))
    if len(table.users) != locked["validation"]["users"] or table.targets is None:
        raise ValueError("Expected the approved Validation training roster and labels")
    settings = locked["best_reranker_config"]
    rank_names, scalar, _ = feature_names(settings)
    ranking = {name: user_normalize(table.raw[name], settings["normalization"]) for name in rank_names}
    scaler = FeatureScaler.fit(table.raw, scalar, torch.arange(len(table.users)))
    features, order = scaler.transform(table.raw, ranking, settings)
    if order != locked["feature_names"]:
        raise ValueError("Feature ordering differs from the approved lock")
    rounds = locked["best_reranker_rounds"]
    model = fit_ranker(features, table.valid, table.targets, settings, rounds)
    return model, scaler


def refit_scores(split, locked, fitted, dataset):
    settings = locked["feature_setup"]
    name = locked["winner"]
    if name in ("RP3Beta", "EASE^R"):
        history = WeightedHistory.from_split(split, CUTOFFS["test"])
        weights = history.matrix(settings["history_gamma"])
        ranker = (
            RP3Beta(history.graph, weights, settings["rp3beta_beta"]) if name == "RP3Beta"
            else EASE(history.graph, weights, settings["ease_lambda"])
        )
        return [(None, ranker.score)]

    excluded = target_review_ids(dataset)
    if name == "Content-LightGCN":
        history = WeightedHistory.from_split(split, CUTOFFS["test"])
        _, vectors, _, _ = prepare_content(split, settings, excluded)
        return list(content_lightgcn_runs(split, history, vectors, settings, locked["content_projection"]))

    config = locked["best_reranker_config"]
    late = name == "LightGCN + TF-IDF/SVD late fusion"
    table, _, _, inputs = prepare_ranking_inputs(
        split, settings, with_targets=False, excluded_review_ids=excluded,
        include_ppr=config["ppr"] and not late,
    )
    if late:
        signal = ValidationFusion.normalize(table.raw["content_pos_minus_neg"])
        return [
            (seed, table.scorer(ValidationFusion.blend(base, ValidationFusion.normalize(base), signal, locked["alpha"])))
            for seed, base in zip(settings["stochastic_seeds"], inputs["bpr"], strict=True)
        ]

    model, scaler = fitted
    names, _, _ = feature_names(config)
    ranking = {name: user_normalize(table.raw[name], config["normalization"]) for name in names}
    features, order = scaler.transform(table.raw, ranking, config)
    if order != locked["feature_names"]:
        raise ValueError("Refit feature order differs from the approved lock")
    scores = predict_ranker(model, features, table.valid, config, locked["best_reranker_rounds"])
    if not torch.isfinite(scores[table.valid]).all():
        raise ValueError("Non-finite refit scores")
    return [(None, table.scorer(scores))]


def approved_lock(output_dir, approved_digest, *, archived_entry_point=None):
    path = output_dir / "locked_config.json"
    if sha256(path) != approved_digest:
        raise ValueError("Supply the exact SHA-256 of the separately approved Validation lock")
    locked = read_json(path)
    if locked["validation"]["split"] != "validation":
        raise ValueError("Expected a Validation-only lock")
    for name, expected in locked["source_sha256"].items():
        source = ROOT / name
        if name == "scripts/run_phase3_final_test.py" and archived_entry_point is not None:
            # Check the original entry point while the current CLI orchestrates archived comparators.
            source = archived_entry_point
        if source_hash(source) != expected:
            raise ValueError(f"Locked source differs: {name}")
    for name, expected in locked["configuration_sha256"].items():
        if source_hash(ROOT / name) != expected:
            raise ValueError(f"Locked configuration differs: {name}")
    if sha256(MANIFEST) != locked["validation"]["evaluation_manifest_sha256"]:
        raise ValueError("Evaluation manifest differs from the approved Validation")
    if sha256(DATASET / "split_manifest.json") != locked["validation"]["split_manifest_sha256"]:
        raise ValueError("Split manifest differs from the approved Validation")
    return locked


def run_locked_test(locked, output_dir, approved_digest, *, dataset=DATASET, manifest=MANIFEST):
    """Refit the approved Validation model, then open the Test roster for inference only."""
    marker = output_dir / "test_scoring_started.json"
    result_path = output_dir / "test_results.json"
    if marker.exists() or result_path.exists():
        raise FileExistsError("One-time Test scoring has already started for this lock")
    fitted = (
        fit_validation_reranker(locked, output_dir / "validation_training_features.pt")
        if locked["winner"] == locked["best_reranker"] else None
    )
    split = load_ranking_split(dataset, "test", manifest)
    sizes = list(map(len, split.candidates_by_user.values()))
    if len(sizes) != 406 or (min(sizes), max(sizes)) != (72, 97):
        raise ValueError("Test roster differs from the registered Snapshot 2 roster")
    rankers = refit_scores(split, locked, fitted, dataset)
    run_info = {"split": "test", "winner": locked["winner"], "approved_lock_sha256": approved_digest}
    with marker.open("x", encoding="utf-8") as stream:
        json.dump(run_info, stream, indent=2)
    runs = [
        evaluate_ranker(split, score, include_per_user=True) | {"seed": seed} for seed, score in rankers
    ]
    if not all(math.isfinite(value) for run in runs for value in run["metrics"].values()):
        raise ValueError("Non-finite Test metrics")
    result = run_info | {"metrics": scores_mean(runs), "runs": runs}
    with result_path.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--approved-lock-sha256", required=True)
    parser.add_argument("--reference-dir", type=Path, required=True)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    from phase3_final_benchmark import run_benchmark

    torch.set_num_threads(1)
    locked = approved_lock(
        OUTPUT, args.approved_lock_sha256,
        archived_entry_point=args.reference_dir / "approved_validation_entry_point.py",
    )
    result = run_benchmark(
        locked, OUTPUT, args.reference_dir, args.approved_lock_sha256, args.source_commit, fit_validation_reranker,
    )
    print(json.dumps(result["test"], indent=2))


if __name__ == "__main__":
    main()
