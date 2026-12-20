"""Select and freeze Phase 3 configurations using only Snapshot 2 Validation."""

from __future__ import annotations

import argparse
from itertools import product
import hashlib
import json
import math
from statistics import fmean
from time import perf_counter

import torch

from phase3_inputs import (
    BASE_CONFIG, DATASET, MANIFEST, OUTPUT, PHASE1, PHASE2, PHASE_CONFIG, ROOT, SEEDS, SETUP,
    content_lightgcn_runs, prepare_ranking_inputs, read_json,
)
from phase3_cross_validation import CrossValidation, FAMILIES, setting_grid
from models.fusion_reranker import ABLATIONS, fold_assignment, grouped_ndcg, tree_backend
from models.opinion_fusion import paired_bootstrap
from models.opinion_validation import ValidationFusion
from run_phase1_cf_experiments import GROUPS, METRICS, OBJECTIVE, group_for, scores_mean, sha256
from webmining.evaluation import evaluate_ranker, load_ranking_split

SOURCES = (
    "src/models/content_lightgcn.py", "src/models/fusion_reranker.py",
    "src/models/lightgcn.py", "src/models/lightgcn_v2.py", "src/models/weighted_history.py",
    "src/models/shallow_cf.py", "src/models/opinion_representation.py", "src/models/opinion_validation.py",
    "src/webmining/evaluation.py", "scripts/phase3_cross_validation.py", "scripts/phase3_inputs.py",
    "scripts/opinion_common.py", "scripts/opinion_extract.py", "scripts/run_phase2_lightgcn_check.py",
    "scripts/run_phase1_cf_experiments.py", "src/models/ppr.py", "src/models/interaction_graph.py",
    "scripts/run_phase3_final_test.py", "scripts/run_phase3_validation.py",
)
FOLD_SEED = 2026
PROJECTION_GRID = {
    "scale": (0.25, 0.75), "dropout": (0.0, 0.25), "projection_l2": (1e-4, 1e-2),
}


def source_hash(path):
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def emit(name, payload):
    path = OUTPUT / name
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(json.dumps(payload, indent=2, allow_nan=False) + "\n")


def evaluate(split, table, scores):
    result = evaluate_ranker(split, table.scorer(scores), include_per_user=True)
    expected = grouped_ndcg(scores, table.valid, table.targets).mean()
    if not math.isclose(float(expected), result["metrics"][OBJECTIVE], abs_tol=1e-12):
        raise ValueError("Phase 3 rank calculation differs from the frozen evaluator")
    return result


def fit_content_cv(split, table, history, vectors, fold_ids):
    trials = []
    for params in product(*PROJECTION_GRID.values()):
        config = dict(zip(PROJECTION_GRID, params, strict=True))
        matrices = []
        for seed, scorer in content_lightgcn_runs(split, history, vectors, SETUP, config):
            name = f"_content_lightgcn_{seed}"
            matrices.append(table.add(name, scorer))
            del table.raw[name]
        scores = torch.stack([
            grouped_ndcg(matrix, table.valid, table.targets) for matrix in matrices
        ]).mean(0)
        trials.append((config, matrices, scores))

    out_of_fold = [torch.zeros_like(table.valid, dtype=torch.float64) for _ in SEEDS]
    selections = []
    for fold in range(5):
        held = fold_ids == fold
        trial = max(trials, key=lambda trial: float(trial[2][~held].mean()))
        config, matrices, fitness = trial
        selections.append({"fold": fold, "projection": config, "fit_ndcg_at_20": float(fitness[~held].mean())})
        for output, matrix in zip(out_of_fold, matrices, strict=True):
            output[held] = matrix[held]
    selected = max(trials, key=lambda trial: float(trial[2].mean()))
    return out_of_fold, {
        "folds": selections, "locked_projection": selected[0],
        "validation_grid": [
            {"projection": config, "mean_ndcg_at_20": float(fitness.mean())}
            for config, _, fitness in trials
        ],
    }


def paired(left, right, users=None):
    base = [run["per_user"] for run in left]
    combined = [run["per_user"] for run in right]
    if len(base) == 1 and len(combined) > 1:
        base *= len(combined)
    if len(combined) == 1 and len(base) > 1:
        combined *= len(base)
    if users is not None:
        base = [[row for row in run if row["user_id"] in users] for run in base]
        combined = [[row for row in run if row["user_id"] in users] for run in combined]
    return paired_bootstrap(base, combined, list(METRICS))


def group_breakdown(evaluations, degree, split):
    groups = {
        user: group_for(degree[next(iter(items))]) for user, items in split.targets_by_user.items()
    }
    output = {}
    for name in GROUPS:
        users = {user for user, group in groups.items() if group == name}
        by_model = {}
        for model, runs in evaluations.items():
            rows = [[row for row in run["per_user"] if row["user_id"] in users] for run in runs]
            by_model[model] = {key: fmean(fmean(row[key] for row in run) for run in rows) for key in METRICS}
        output[name] = {"users": len(users), "metrics_by_model": by_model, "user_set": users}
    return output


def baseline_matrices(table, inputs):
    popularity = table.add("_popularity", lambda _user, item: inputs["degree"][item])
    del table.raw["_popularity"]
    baselines = {
        "Popularity": [popularity], "PPR": [table.raw["ppr"]], "LightGCN original": inputs["original"],
        "LightGCN BPR+neg": inputs["bpr"], "EASE^R": [table.raw["ease"]], "RP3Beta": [table.raw["rp3beta"]],
    }
    late_signal = ValidationFusion.normalize(table.raw["content_pos_minus_neg"])
    baselines["LightGCN + TF-IDF/SVD late fusion"] = [
        ValidationFusion.blend(base, ValidationFusion.normalize(base), late_signal, 0.3)
        for base in inputs["bpr"]
    ]
    return baselines


def verify_approved(evaluations, phase1, phase2):
    names = {
        "Popularity": "Popularity", "PPR": "PPR", "LightGCN original": "LightGCN original",
        "LightGCN BPR+neg": "LightGCN v2 negatives", "EASE^R": "EASE", "RP3Beta": "RP3Beta",
    }
    anchors = {name: phase1["models"][prior]["metrics"] for name, prior in names.items()}
    anchors["LightGCN + TF-IDF/SVD late fusion"] = (
        phase2["fusion"]["LightGCN v2 negatives"]["review_content/content_pos_minus_neg"]["metrics"]
    )
    for name, anchor in anchors.items():
        values = scores_mean(evaluations[name])
        if any(not math.isclose(values[key], anchor[key], abs_tol=1e-10) for key in METRICS):
            raise ValueError(f"Prior phase parity failed for {name}: {values} != {anchor}")


def main():
    from phase3_report import render

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    start = perf_counter()
    torch.set_num_threads(1)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    if (OUTPUT / "locked_config.json").exists():
        raise FileExistsError("Validation is already locked in this output directory")
    backend = tree_backend()
    split = load_ranking_split(DATASET, "validation", MANIFEST)
    phase1, phase2 = read_json(PHASE1), read_json(PHASE2)
    manifest_sha = split.evaluation_manifest_sha256
    if not manifest_sha == phase1["provenance"]["evaluation_manifest_sha256"] == phase2["provenance"]["evaluation_manifest_sha256"]:
        raise ValueError("Expected the same approved Snapshot 2 manifest for all phases")
    # Validation features come from the registered train snapshot and exclude its held-out IDs.
    # No test target records are parsed by the Validation run.
    excluded_ids = frozenset(row["review_id"] for row in split.targets)
    table, history, vectors, inputs = prepare_ranking_inputs(
        split, SETUP, with_targets=True, excluded_review_ids=excluded_ids, include_original=True,
    )
    if inputs["valid_text_reviews"] != phase2["mapping"]["validation"]["eligible_text_reviews"]:
        raise ValueError("Pre-cutoff text inventory does not match the approved Phase 2 validation")
    if len(table.users) != 565 or int(table.valid.sum()) != 52179:
        raise ValueError("Snapshot 2 Validation roster changed")
    fold_ids = fold_assignment(table.users, seed=FOLD_SEED)
    matrices = baseline_matrices(table, inputs)
    evaluations = {
        name: [evaluate(split, table, matrix) for matrix in runs] for name, runs in matrices.items()
    }
    verify_approved(evaluations, phase1, phase2)
    print("Confirmed approved Phase 1/2 baseline parity", flush=True)

    neural, neural_selection = fit_content_cv(split, table, history, vectors, fold_ids)
    evaluations["Content-LightGCN"] = [evaluate(split, table, matrix) for matrix in neural]
    cv = CrossValidation(table, fold_ids)
    rerankers = {}
    for family in FAMILIES:
        for ablation in ABLATIONS:
            label = f"{family}/{ablation}"
            print(f"Nested CV {label} ({backend})", flush=True)
            trials = [cv.inner_objectives(settings) for settings in setting_grid(family, ablation, backend)]
            scores, details = cv.fit_outer(trials)
            evaluations[label] = [evaluate(split, table, scores)]
            rerankers[label] = details

    results = {name: scores_mean(runs) for name, runs in evaluations.items()}
    best = max(rerankers, key=lambda name: results[name][OBJECTIVE])
    best_cf = max(
        (name for name in rerankers if name.endswith("/cf")), key=lambda name: results[name][OBJECTIVE],
    )
    same_family_cf = best.split("/")[0] + "/cf"
    references = ("LightGCN original", "RP3Beta", best_cf, same_family_cf)
    # The strongest approved stand-alone/fusion comparators remain eligible if neither new family improves them.
    winner = max(
        (best, "Content-LightGCN", "RP3Beta", "EASE^R", "LightGCN + TF-IDF/SVD late fusion"),
        key=lambda name: results[name][OBJECTIVE],
    )

    groups = group_breakdown(evaluations, inputs["degree"], split)
    for group in groups.values():
        users = group.pop("user_set")
        group["best_reranker_paired"] = {
            name: paired(evaluations[name], evaluations[best], users)
            for name in ("RP3Beta", "LightGCN BPR+neg", best_cf)
        }
    digest = {
        "split": "validation", "source_commit": args.source_commit, "evaluation_manifest_sha256": manifest_sha,
        "split_manifest_sha256": sha256(DATASET / "split_manifest.json"), "users": len(table.users),
        "candidate_pairs": int(table.valid.sum()), "eligible_text_reviews": inputs["valid_text_reviews"],
        "phase1_metrics_sha256": sha256(PHASE1), "phase2_metrics_sha256": sha256(PHASE2),
        "torch": torch.__version__, "gbdt_backend": backend, "fold_seed": FOLD_SEED,
        "seeds": SEEDS, "seconds": perf_counter() - start,
    }
    locked = {
        "winner": winner, "best_reranker": best, "best_reranker_config": rerankers[best]["refit_settings"],
        "best_reranker_rounds": rerankers[best]["refit_rounds"],
        "content_projection": neural_selection["locked_projection"], "feature_setup": SETUP,
        "validation": digest, "validation_ndcg_at_20": results[winner][OBJECTIVE],
        "source_sha256": {name: source_hash(ROOT / name) for name in SOURCES},
        "configuration_sha256": {str(path.relative_to(ROOT)): source_hash(path) for path in (
            BASE_CONFIG, PHASE_CONFIG, ROOT / SETUP["lexicon_path"],
        )},
    }
    if winner in rerankers:
        locked["feature_names"] = feature_names_for_lock(rerankers[best]["refit_settings"])
    elif winner == "Content-LightGCN":
        locked["feature_names"] = ["item_tfidf_svd_32"]
    elif winner == "LightGCN + TF-IDF/SVD late fusion":
        locked["feature_names"] = ["lightgcn_bpr_neg", "content_pos_minus_neg"]
        locked["alpha"] = 0.3
    else:
        locked["feature_names"] = ["rp3beta" if winner == "RP3Beta" else "ease"]

    validation_features = OUTPUT / "validation_training_features.pt"
    with validation_features.open("xb") as stream:
        torch.save({"users": table.users, "items": table.items, "raw": table.raw,
                    "valid": table.valid, "targets": table.targets}, stream)
    locked["validation_features_sha256"] = sha256(validation_features)
    details = {
        "provenance": digest, "models": results, "rerankers": rerankers, "best_reranker": best,
        "best_cf_reranker": best_cf, "winner": winner, "neural_selection": neural_selection,
        "paired_best_reranker": {
            name: paired(evaluations[name], evaluations[best]) for name in dict.fromkeys(references)
        },
        "content_lightgcn_paired": {
            name: paired(evaluations[name], evaluations["Content-LightGCN"])
            for name in ("LightGCN BPR+neg", "LightGCN + TF-IDF/SVD late fusion")
        },
        "subgroups": groups, "fold_users": {fold: int((fold_ids == fold).sum()) for fold in range(5)},
    }
    emit("metrics.json", details)
    emit("per_user_ranks.json", {
        "validation_folds": dict(zip(table.users, fold_ids.tolist(), strict=True)),
        "per_user": {name: [run["per_user"] for run in runs] for name, runs in evaluations.items()},
    })
    emit("locked_config.json", locked)
    report = OUTPUT / "validation_report.md"
    with report.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(render(details, locked))
    print(f"Validation complete. Locked {winner}: {results[winner][OBJECTIVE]:.6f}", flush=True)


def feature_names_for_lock(settings):
    from models.fusion_reranker import feature_names

    return [name for group in feature_names(settings) for name in group]


if __name__ == "__main__":
    main()
