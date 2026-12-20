"""One-shot Snapshot 2 scoring across the approved benchmark lineage."""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
import json
import os
import platform
from time import perf_counter

import torch

from phase3_inputs import (
    DATASET, MANIFEST, ROOT, RecencyPopularity, WeightedHistory,
    content_lightgcn_runs, prepare_content, prepare_ranking_inputs,
)
from models.fusion_reranker import feature_names, predict_ranker, user_normalize
from models.opinion_fusion import fusion_scorer, load_opinions, normalized_scores
from models.opinion_representation import CUTOFFS, before_cutoff, content_features, target_review_ids
from models.opinion_validation import ValidationFusion, median_spearman
from opinion_profiles import available_review_ids
from run_phase1_cf_experiments import GROUPS, METRICS, cpu_description, group_for, scores_mean, sha256
from run_phase3_validation import paired, source_hash
from webmining.evaluation import evaluate_ranker, load_ranking_split, read_json, read_jsonl

APPROVED_PHASE3_METRICS = "63ce4288209cb40bbbe53c732371423ed86b53fe81a98fc7c4d18660b92457e3"
ARCHIVE_MAIN = "3ba083f9751c85ac0e9be6495527d6145acb02f7"
POP = "Popularity"
PPR = "PPR"
ORIGINAL = "LightGCN original"
LEGACY_LEX = "LightGCN + Lexicon v0"
LEGACY_DEBERTA = "LightGCN + DeBERTa v0"
RECENCY = "RecencyPopularity"
EASE = "EASE^R"
RP3 = "RP3Beta"
BPR = "LightGCN BPR+neg"
LATE = "LightGCN BPR+neg + TF-IDF/SVD late fusion"
CONTENT = "Content-LightGCN"
RP3_LATE = "RP3Beta + TF-IDF/SVD late fusion"
LINEAR_CF = "CF-only Linear + Interaction"
GBDT_CF = "CF-only LightGBM"
WINNER = "Full Linear + Interaction"
ORDER = (
    POP, PPR, ORIGINAL, LEGACY_LEX, LEGACY_DEBERTA, RECENCY, EASE, RP3, BPR,
    LATE, CONTENT, RP3_LATE, LINEAR_CF, GBDT_CF, WINNER,
)
SUBGROUP_MODELS = (POP, PPR, ORIGINAL, RP3, EASE, LATE, GBDT_CF, WINNER)
CONTRASTS = (
    (WINNER, ORIGINAL), (WINNER, RP3), (WINNER, LINEAR_CF), (WINNER, GBDT_CF), (LATE, BPR),
)
LEGACY_REFS = {LEGACY_LEX: "lexicon", LEGACY_DEBERTA: "deberta"}
PHASE3_NAMES = {
    POP: "Popularity", PPR: "PPR", ORIGINAL: "LightGCN original", EASE: "EASE^R",
    RP3: "RP3Beta", BPR: "LightGCN BPR+neg", CONTENT: "Content-LightGCN",
    LATE: "LightGCN + TF-IDF/SVD late fusion", LINEAR_CF: "linear_interaction/cf",
    GBDT_CF: "gbdt/cf", WINNER: "linear_interaction/full",
}
OUTPUT_NAMES = (
    "test_scoring_started.json", "final_metrics.json", "final_per_user_ranks.json",
    "final_benchmark_report.md", "test_results.json",
)
P2_SIGNAL = "review_content/content_pos_minus_neg"


def json_out(path, payload):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(payload, stream, indent=2, allow_nan=False)
        stream.write("\n")


def comparable(left, right):
    return all(abs(left[key] - right[key]) <= 1e-12 for key in METRICS)


def read_verified(path, digest):
    if sha256(path) != digest:
        raise ValueError(f"Unapproved input bytes: {path}")
    return read_json(path)


def archived_model_metrics(entry):
    if "metrics" in entry:
        return entry["metrics"]
    return {name: value["mean"] for name, value in entry["summary"].items()}


def validate_archive(entry, locked):
    for key in ("evaluation_manifest_sha256", "split_manifest_sha256"):
        if entry[key] != locked["validation"][key]:
            raise ValueError(f"Legacy benchmark archive differs from the approved {key}")


def load_archives(references, locked):
    manifest = read_json(references / "reference_manifest.json")
    if manifest["archive_commit"] != ARCHIVE_MAIN:
        raise ValueError("Expected benchmark artifacts from the integrated origin/main commit")
    for path, expected in manifest["files_sha256"].items():
        if sha256(references / path) != expected:
            raise ValueError(f"Final benchmark input archive changed: {path}")

    archives = {}
    for label in ("graph", "lexicon", "deberta"):
        metrics = read_json(references / label / "graph_metrics.json")
        ranks = read_json(references / label / "graph_models_per_user.json")
        validate_archive(metrics, locked)
        validate_archive(ranks, locked)
        archives[label] = {"metrics": metrics, "ranks": ranks}
        if label != "graph":
            handoff_file = references / label / "opinion_handoff.json"
            handoff = read_json(handoff_file)
            benchmark = metrics["opinion"]
            if benchmark["source_commit"] != handoff["opinion_source_commit"]:
                raise ValueError(f"Legacy source mismatch: {label}")
            if benchmark["opinion_handoff_sha256"] != sha256(handoff_file):
                raise ValueError(f"Legacy opinion handoff digest mismatch: {label}")
            profile = read_json(references / label / "opinion_profiles_test.json")
            inputs = profile["input_sha256"]
            if profile["cutoff_utc"] != "2025-01-01T00:00:00Z" or (
                inputs["split_manifest"] != locked["validation"]["split_manifest_sha256"]
                or inputs["reviews"] != sha256(DATASET / "opinion_refit_candidates.jsonl")
            ):
                raise ValueError(f"Legacy profile input is outside the registered refit: {label}")
            if label == "lexicon" and handoff["splits"]["test"]["profile_sha256"] != sha256(
                references / label / "opinion_profiles_test.json"
            ):
                raise ValueError("Legacy Lexicon profile digest mismatch")
            archives[label]["profiles"] = profile
    return archives, manifest


def validation_choices(locked, references):
    first = read_verified(references / "phase1_metrics.json", locked["validation"]["phase1_metrics_sha256"])
    second = read_verified(references / "phase2_metrics.json", locked["validation"]["phase2_metrics_sha256"])
    third = read_verified(references / "phase3_metrics.json", APPROVED_PHASE3_METRICS)
    if third["provenance"] != locked["validation"] or third["winner"] != locked["winner"]:
        raise ValueError("The approved Phase 3 metrics and lock disagree")
    if locked["winner"] != "linear_interaction/full":
        raise ValueError("Unexpected final benchmark winner")
    expected = {"gamma": 0.5, "lambda": 100}
    if first["models"]["EASE"]["parameters"] != expected:
        raise ValueError("EASE configuration differs from the approved Phase 1 selection")
    if first["models"]["RP3Beta"]["parameters"] != {"gamma": 0.5, "beta": 0.2}:
        raise ValueError("RP3Beta configuration differs from the approved Phase 1 selection")
    if locked["feature_setup"]["history_gamma"] != 0.5 or locked["feature_setup"]["neural_epochs"] != 10:
        raise ValueError("Frozen graph configuration changed")

    choices = {}
    for label, name in ((LATE, "LightGCN v2 negatives"), (RP3_LATE, "RP3Beta")):
        selection = second["fusion"][name][P2_SIGNAL]
        fold_params = [(row["signal"], row["alpha"]) for row in selection["folds"]]
        # Phase 2 stored an OOF policy. The modal validation choice supplies one fixed Test setting.
        mode = Counter(fold_params).most_common(1)[0][0]
        choices[label] = {
            "dimensions": int(mode[0].removeprefix("content_")), "alpha": mode[1],
            "val_folds": [{"signal": signal, "alpha": alpha} for signal, alpha in fold_params],
            "rule": "most frequent Validation-fold configuration",
        }
    if choices[LATE]["dimensions"] != locked["feature_setup"]["content_dimensions"]:
        raise ValueError("Approved content dimensions no longer match Phase 2")
    if third["neural_selection"]["locked_projection"] != locked["content_projection"]:
        raise ValueError("Approved Content-LightGCN projection differs from Validation")
    recency = next(
        row["metrics"] for row in first["validation_grid"]["RecencyPopularity"]
        if row["parameters"] == {"gamma": 0.5}
    )
    return {
        "phase3": third, "recency_val_metrics": recency,
        "rp3_late_val_metrics": second["fusion"]["RP3Beta"][P2_SIGNAL]["metrics"], "late": choices,
    }


def freeze_rerankers(locked, third, feature_path, fit_validation_reranker):
    frozen = {}
    candidates = {WINNER: locked}
    for label in (LINEAR_CF, GBDT_CF):
        result = third["rerankers"][PHASE3_NAMES[label]]
        config = result["refit_settings"]
        candidates[label] = locked | {
            "best_reranker_config": config, "best_reranker_rounds": result["refit_rounds"],
            "feature_names": [name for group in feature_names(config) for name in group],
        }
    winner_record = third["rerankers"][PHASE3_NAMES[WINNER]]
    if winner_record["refit_settings"] != locked["best_reranker_config"]:
        raise ValueError("Frozen winner differs from the approved reranker configuration")
    if third["best_cf_reranker"] != PHASE3_NAMES[GBDT_CF]:
        raise ValueError("Unexpected strongest CF-only comparator")
    for label, candidate in candidates.items():
        print(f"Fitting from Validation only: {label}", flush=True)
        model, scaler = fit_validation_reranker(candidate, feature_path)
        frozen[label] = {
            "model": model, "scaler": scaler, "config": candidate["best_reranker_config"],
            "rounds": candidate["best_reranker_rounds"], "feature_names": candidate["feature_names"],
        }
    return frozen


def audit_refit(split, archives, excluded):
    cutoff = CUTOFFS["test"]
    current_targets = {row["review_id"] for row in split.targets}
    history_ids = {row["review_id"] for row in split.history_rows}
    if current_targets & history_ids:
        raise ValueError("Test target review found in graph history")
    for row in split.history_rows:
        if not all(before_cutoff(row.get(key), cutoff) for key in ("timestamp", "available_after_utc")):
            raise ValueError("Refit interaction metadata crosses the cutoff")
    legacy = read_jsonl(DATASET / "opinion_refit_candidates.jsonl")
    reviewed = available_review_ids(legacy, cutoff, excluded)
    if not {row["review_id"] for row in legacy} <= history_ids:
        raise ValueError("Registered opinion refit rows are outside the graph history")
    if reviewed & excluded:
        raise ValueError("Target review entered legacy opinion profiles")
    if any(
        len(reviewed) != archive["profiles"]["reviews_available_before_cutoff"]
        for key, archive in archives.items() if key != "graph"
    ):
        raise ValueError("Legacy opinion coverage differs from the registered pre-cutoff source")
    return {
        "interaction_rows": len(split.history_rows), "test_target_review_overlaps": 0,
        "past_validation_reviews_kept_as_interactions": len((excluded - current_targets) & history_ids),
        "all_target_review_ids_blocked_from_text": len(excluded),
        "opinion_refit_export_rows": len(legacy), "legacy_text_rows_before_cutoff_and_not_targets": len(reviewed),
        "latest_interaction_availability": max(row["available_after_utc"] for row in split.history_rows),
    }


def late_score(table, base, signal, alpha):
    return table.scorer(ValidationFusion.blend(base, ValidationFusion.normalize(base), signal, alpha))


def apply_frozen(table, frozen):
    config = frozen["config"]
    names, _, _ = feature_names(config)
    ranking = {name: user_normalize(table.raw[name], config["normalization"]) for name in names}
    features, order = frozen["scaler"].transform(table.raw, ranking, config)
    if order != frozen["feature_names"]:
        raise ValueError("Refit feature order differs from frozen Validation model")
    score = predict_ranker(frozen["model"], features, table.valid, config, frozen["rounds"])
    if not torch.isfinite(score[table.valid]).all():
        raise ValueError("Non-finite refit candidate score")
    return table.scorer(score)


def build_test_scorers(split, locked, verification, references, selection, frozen):
    settings = locked["feature_setup"]
    seeds = settings["stochastic_seeds"]
    excluded = target_review_ids(DATASET)
    audit = audit_refit(split, verification, excluded)
    table, history, vectors, inputs = prepare_ranking_inputs(
        split, settings, with_targets=False, excluded_review_ids=excluded, include_original=True, include_ppr=True,
    )
    audit["strict_review_text_count"] = inputs["valid_text_reviews"]
    original = [(seed, table.scorer(matrix)) for seed, matrix in zip(seeds, inputs["original"], strict=True)]
    recency = RecencyPopularity(history.graph, history.matrix(settings["history_gamma"]))
    scorers = {
        POP: [(None, lambda _user, item: inputs["degree"][item])],
        PPR: [(None, table.scorer(table.raw["ppr"]))], ORIGINAL: original,
        RECENCY: [(None, recency.score)], EASE: [(None, table.scorer(table.raw["ease"]))],
        RP3: [(None, table.scorer(table.raw["rp3beta"]))],
        BPR: [(seed, table.scorer(matrix)) for seed, matrix in zip(seeds, inputs["bpr"], strict=True)],
    }
    original_normalized = [(seed, base, normalized_scores(split, base)) for seed, base in original]
    for label, name in LEGACY_REFS.items():
        opinions = load_opinions(references / name, split, allow_unvalidated=True)
        alpha = verification[name]["metrics"]["opinion"]["selected_alpha"]
        scorers[label] = [
            (seed, fusion_scorer(base, norm, opinions, alpha)) for seed, base, norm in original_normalized
        ]

    late = selection["late"]
    signal = ValidationFusion.normalize(table.raw["content_pos_minus_neg"])
    scorers[LATE] = [
        (seed, late_score(table, base, signal, late[LATE]["alpha"]))
        for seed, base in zip(seeds, inputs["bpr"], strict=True)
    ]
    scorers[CONTENT] = list(content_lightgcn_runs(split, history, vectors, settings, locked["content_projection"]))

    rp3_choice = late[RP3_LATE]
    _, vectors16, positive, negative = prepare_content(
        split, settings | {"content_dimensions": rp3_choice["dimensions"]}, excluded,
    )
    label_rows = list(content_features(split, vectors16, positive, negative))
    combined = {}
    for row in label_rows:
        pos, neg = row["content_sim_pos"], row["content_sim_neg"]
        combined[row["user_id"], row["item_id"]] = (
            float("nan") if pos is None else pos - settings["negative_weight"] * (neg or 0.0)
        )
    rp3_matrix = table.add("_rp3_content", lambda user, item: combined[user, item])
    scorers[RP3_LATE] = [
        (None, late_score(table, table.raw["rp3beta"], ValidationFusion.normalize(rp3_matrix), rp3_choice["alpha"]))
    ]
    for label, fit in frozen.items():
        scorers[label] = [(None, apply_frozen(table, fit))]
    return scorers, table, audit, inputs["degree"]


def phase_validation_results(selection, archives, references, locked):
    phase3_ranks = read_json(references / "phase3_validation_ranks.json")
    rank_rows = {
        label: phase3_ranks["per_user"][prior] for label, prior in PHASE3_NAMES.items()
    }
    metrics = {label: selection["phase3"]["models"][prior] for label, prior in PHASE3_NAMES.items()}
    for label, name in LEGACY_REFS.items():
        ref = archives[name]
        metrics[label] = archived_model_metrics(ref["metrics"]["splits"]["validation"]["models"]["lightgcn_opinion"])
        rank_rows[label] = [ref["ranks"]["splits"]["validation"]["lightgcn_opinion"][str(seed)]
                            for seed in locked["feature_setup"]["stochastic_seeds"]]
    metrics[RP3_LATE] = selection["rp3_late_val_metrics"]
    rp3_ranks = read_json(references / "phase2_rp3_validation_ranks.json")
    rank_rows[RP3_LATE] = rp3_ranks["ranks"]
    metrics[RECENCY] = selection["recency_val_metrics"]
    split = load_ranking_split(DATASET, "validation", MANIFEST)
    history = WeightedHistory.from_split(split, CUTOFFS["validation"])
    score = RecencyPopularity(history.graph, history.matrix(0.5)).score
    recap = evaluate_ranker(split, score, include_per_user=True)
    if not comparable(recap["metrics"], metrics[RECENCY]):
        raise ValueError("Frozen RecencyPopularity Validation row differs from Phase 1 grid")
    rank_rows[RECENCY] = [recap["per_user"]]
    return metrics, rank_rows


def legacy_parity(results, archives, seeds):
    evidence = {}
    for label, name, source in (
        (POP, "popularity", "graph"), (PPR, "ppr", "graph"), (ORIGINAL, "lightgcn", "graph"),
        (LEGACY_LEX, "lightgcn_opinion", "lexicon"), (LEGACY_DEBERTA, "lightgcn_opinion", "deberta"),
    ):
        archive = archives[source]
        ref = archive["metrics"]["splits"]["test"]["models"][name]
        ref_users = archive["ranks"]["splits"]["test"][name]
        reference_metrics = archived_model_metrics(ref)
        actual_metrics = scores_mean(results[label])
        if "runs" in ref:
            expected = [ref_users[str(seed)] for seed in seeds]
            per_seed = all(
                run["seed"] == seed and anchor["seed"] == seed and comparable(run["metrics"], anchor["metrics"])
                for run, anchor, seed in zip(results[label], ref["runs"], seeds, strict=True)
            )
        else:
            expected = [ref_users]
            per_seed = True
        ranks_match = all(
            [row["user_id"] for row in run["per_user"]] == [row["user_id"] for row in target]
            and [row["target_ranks"] for row in run["per_user"]] == [row["target_ranks"] for row in target]
            and [row["candidate_count"] for row in run["per_user"]] == [row["candidate_count"] for row in target]
            for run, target in zip(results[label], expected, strict=True)
        )
        evidence[label] = {
            "metric_parity": comparable(actual_metrics, reference_metrics),
            "seed_metric_parity": per_seed, "per_user_rank_parity": ranks_match,
            "expected": reference_metrics, "observed": actual_metrics,
        }
    return evidence


def feature_diagnostics(table, profiles):
    item_only = {
        item: 0.5 + 0.5 * sum(
            prior * profiles["item_profiles"].get(item, {}).get(aspect, 0.0)
            for aspect, prior in profiles["aspect_prior"].items()
        )
        for items in table.items for item in items
    }
    diagnostics = {}
    for signal in ("content_sim_pos", "content_sim_neg", "content_pos_minus_neg",
                   "aspect_cosine_sim", "aspect_residual_score"):
        values = table.raw[signal]
        valid = values.isfinite() & table.valid
        rows = [
            {"user_id": user, "item_id": item, "score": float(values[index, pos])}
            for index, (user, items) in enumerate(zip(table.users, table.items, strict=True))
            for pos, item in enumerate(items) if bool(valid[index, pos])
        ]
        diagnostics[signal] = {
            "pairs": int(valid.sum()), "total_pairs": int(table.valid.sum()),
            "users": int(valid.any(1).sum()), "total_users": len(table.users),
            "spearman_vs_item_only": median_spearman(rows, "score", item_only),
        }
    return diagnostics


def subgroups(split, runs, degree):
    group_by_user = {
        user: group_for(degree[next(iter(items))]) for user, items in split.targets_by_user.items()
    }
    rows = {}
    for group in GROUPS:
        users = {user for user, member in group_by_user.items() if member == group}
        group_scores = {}
        for name in SUBGROUP_MODELS:
            filtered = [[row for row in result["per_user"] if row["user_id"] in users]
                        for result in runs[name]]
            group_scores[name] = {
                key: sum(sum(row[key] for row in subset) / len(subset) for subset in filtered) / len(filtered)
                for key in ("recall_at_20", "ndcg_at_20")
            } if users else {}
        rows[group] = {"users": len(users), "metrics": group_scores}
    return rows, group_by_user


def library_versions():
    result = {"torch": str(torch.__version__)}
    for name in ("numpy", "scipy", "scikit-learn", "lightgbm"):
        try:
            result[name] = version(name)
        except PackageNotFoundError:
            result[name] = None
    return result


def run_benchmark(locked, output_dir, reference_dir, approved_digest, source_commit, fit_validation_reranker):
    from phase3_final_report import render

    start = perf_counter()
    output_dir.mkdir(parents=True, exist_ok=True)
    if any((output_dir / name).exists() for name in OUTPUT_NAMES):
        raise FileExistsError("This lock already has a Test scoring marker or final output")

    selection = validation_choices(locked, reference_dir)
    frozen = freeze_rerankers(
        locked, selection["phase3"], output_dir / "validation_training_features.pt", fit_validation_reranker,
    )
    after_fit = perf_counter()
    print("Validation fit complete for all three rerankers and scalers", flush=True)
    archives, evidence = load_archives(reference_dir, locked)
    val_metrics, val_ranks = phase_validation_results(selection, archives, reference_dir, locked)

    print("Loading the registered Test refit snapshot", flush=True)
    split = load_ranking_split(DATASET, "test", MANIFEST)
    sizes = list(map(len, split.candidates_by_user.values()))
    if len(sizes) != 406 or (min(sizes), max(sizes)) != (72, 97):
        raise ValueError("Test roster differs from the approved Snapshot 2 contract")
    scorers, table, audit, degree = build_test_scorers(split, locked, archives, reference_dir, selection, frozen)
    if set(scorers) != set(ORDER):
        raise ValueError("The final scorer roster is incomplete")
    diagnostic = feature_diagnostics(table, archives["lexicon"]["profiles"])

    marker = {
        "split": "test", "winner": locked["winner"], "approved_lock_sha256": approved_digest,
        "source_commit": source_commit, "started_at_utc": datetime.now(timezone.utc).isoformat(),
        "models": list(ORDER), "users": len(sizes), "candidates": sum(sizes),
    }
    json_out(output_dir / "test_scoring_started.json", marker)
    scored_at = perf_counter()
    results = {}
    for name in ORDER:
        print(f"One-shot Test scoring: {name}", flush=True)
        results[name] = [
            evaluate_ranker(split, score, include_per_user=True) | {"seed": seed}
            for seed, score in scorers[name]
        ]

    test_ranks = {
        label: [{"seed": run["seed"], "users": run["per_user"]} for run in values]
        for label, values in results.items()
    }
    groups, group_by_user = subgroups(split, results, degree)
    json_out(output_dir / "final_per_user_ranks.json", {
        "provenance": marker, "validation": val_ranks, "test": test_ranks, "test_popularity_group": group_by_user,
    })

    winner_fit = frozen[WINNER]
    weights = dict(zip(winner_fit["feature_names"], winner_fit["model"].tolist(), strict=True))
    legacy = legacy_parity(results, archives, locked["feature_setup"]["stochastic_seeds"])
    durations = {"validation_fit": after_fit - start, "pre_scoring": scored_at - start}
    model_settings = {
        "refit": locked["feature_setup"], "rerankers": {
            label: {key: value[key] for key in ("config", "rounds", "feature_names")}
            for label, value in frozen.items()
        },
        "legacy_alpha": {label: archives[name]["metrics"]["opinion"]["selected_alpha"]
                         for label, name in LEGACY_REFS.items()},
        "late_fusion": selection["late"], "content_lightgcn_projection": locked["content_projection"],
    }
    payload = {
        "provenance": marker | {
            "validation_source_commit": locked["validation"]["source_commit"], "legacy_main_commit": ARCHIVE_MAIN,
            "evaluation_manifest_sha256": sha256(MANIFEST),
            "snapshot_manifest_sha256": sha256(DATASET / "snapshot_manifest.json"),
            "split_manifest_sha256": sha256(DATASET / "split_manifest.json"),
            "input_sha256": {
                name: sha256(DATASET / name)
                for name in ("refit_reviews.jsonl", "opinion_refit_candidates.jsonl", "seen_items_before_test.jsonl")
            },
            "validation_training_features_sha256": locked["validation_features_sha256"],
            "reference_file_sha256": evidence["files_sha256"],
            "runtime_source_sha256": {
                name: source_hash(ROOT / name) for name in (
                    "scripts/run_phase3_final_test.py", "scripts/phase3_final_benchmark.py",
                    "scripts/phase3_final_report.py",
                )
            },
            "frozen_sources_sha256": locked["source_sha256"],
            "test_cutoff_utc": "2025-01-01T00:00:00Z", "validation_cutoff_utc": "2024-01-01T00:00:00Z",
            "seeds": locked["feature_setup"]["stochastic_seeds"], "libraries": library_versions(),
            "python": platform.python_version(), "platform": platform.platform(),
            "hardware": {"device": "cpu", "cpu": cpu_description(), "logical_cpus": os.cpu_count(),
                         "torch_threads": torch.get_num_threads()},
            "runtime_seconds": durations, "validation_users": locked["validation"]["users"],
        },
        "validation": val_metrics, "test": {name: scores_mean(runs) for name, runs in results.items()},
        "test_seed_metrics": {name: [{key: row[key] for key in ("seed", "metrics")} for row in runs]
                              for name, runs in results.items()},
        "test_paired_bootstrap": [
            {"model": name, "reference": base, "comparison": paired(results[base], results[name])}
            for name, base in CONTRASTS
        ],
        "test_subgroups": groups, "test_feature_diagnostics": diagnostic,
        "baseline_parity": legacy, "refit_audit": audit, "locked_model_settings": model_settings,
        "winner_standardized_weights": weights, "winner_validation_scaler": winner_fit["scaler"].statistics,
    }
    durations["test_scoring_and_analysis"] = perf_counter() - scored_at
    durations["total"] = perf_counter() - start
    json_out(output_dir / "final_metrics.json", payload)
    with (output_dir / "final_benchmark_report.md").open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(render(payload, ORDER, SUBGROUP_MODELS))
    return payload
