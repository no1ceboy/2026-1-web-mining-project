"""Build Phase 2 features and compare opinion fusion on Snapshot 2 Validation."""

from __future__ import annotations

from collections import Counter
import argparse
import csv
import json
import math
import platform
from time import perf_counter

from run_phase1_cf_experiments import (
    DATASET, GROUPS, MANIFEST, METRICS, OBJECTIVE, REGISTERED, ROOT, SEEDS, RP3Beta,
    WeightedHistory, group_for, load_ranking_split, paired_bootstrap, read_json, scores_mean, sha256, torch,
)
from run_phase2_lightgcn_check import OUTPUT, SUPPLEMENT_NAME, approved_phase1, bpr_negative_runs
from opinion_common import read_annotations
from opinion_evaluate import compare, gold_labels, label_sets, merge_sentiments
from opinion_extract import AspectMatcher, LexiconSentiment, extract
from models.opinion_fusion import ALPHAS
from models.opinion_representation import (
    CUTOFFS, aspect_features, aspect_profiles, content_features, content_vectors, coverage,
    eligible_reviews, history_edges, target_review_ids,
)
from models.opinion_semantic_mapping import SemanticMapper, dense_content_vectors, load_minilm, map_terms
from models.opinion_validation import ValidationFusion, median_spearman
from webmining.evaluation import read_jsonl

ASPECT_FIELDS = ("aspect_cosine_sim", "aspect_dot", "aspect_residual_score")
RAW = ROOT / "outputs/deberta_snapshot2_exploratory/extraction/raw_predictions.jsonl"
DEV = ROOT / "outputs/end2end_development"
LEXICON = ROOT / "configs/aspect_lexicon_v0.json"
OLD_PROFILES = REGISTERED / "opinion_profiles/opinion_profiles_validation.json"
CONFIG = {
    "cutoffs_utc_epoch": CUTOFFS, "history_gamma": 0.5, "negative_weight": 0.15,
    "shrinkage": 2.0, "own_prior": 4.0, "own_cap": 0.5,
    "content_dimensions": [16, 32, 64], "lexical_thresholds": [0.04, 0.06, 0.08, 0.1, 0.12, 0.16, 0.2, 0.25, 0.3, 0.4],
    "minilm_thresholds": [0.25, 0.3, 0.35, 0.4, 0.45, 0.5, 0.55, 0.6, 0.65, 0.7],
    "alphas": ALPHAS, "folds": 5, "seeds": SEEDS, "bootstrap_replicates": 2000,
}
EXACT_ONLY = 2.0


def calibrate_mapper(lexicon, minilm, excluded):
    raw = read_jsonl(DEV / "raw_predictions.jsonl")
    labels, _ = label_sets(read_annotations(DEV / "assistant_development_labels.csv"))
    reference, _, pending = gold_labels(labels)
    ids = frozenset(reference)
    if len(ids) != 50 or pending or ids & excluded or not {row["review_id"] for row in raw} <= ids:
        raise ValueError("Expected the 50 development-only review IDs and no frozen targets")
    mapper = SemanticMapper(lexicon["aspects"], minilm)
    similarities = mapper.similarities(raw)
    thresholds = CONFIG["minilm_thresholds"] if minilm is not None else CONFIG["lexical_thresholds"]

    def diagnostic(threshold):
        records, stats = map_terms(raw, similarities, threshold, mapper.aspects)
        mentions = {}
        for row in records:
            mentions.setdefault(row["review_id"], {}).setdefault(row["aspect"], []).append(row["sentiment"])
        predicted = {
            review: {aspect: merge_sentiments(values) for aspect, values in by_aspect.items()}
            for review, by_aspect in mentions.items()
        }
        comparison, _, _, _ = compare(reference, predicted, mapper.aspects, ids)
        return {"threshold": threshold, "mapping": stats, "AI_draft_agreement": comparison}

    grid = [diagnostic(threshold) for threshold in thresholds]
    exact = diagnostic(EXACT_ONLY)
    selected = max(grid + [exact], key=lambda d: (d["AI_draft_agreement"]["micro"]["f1"] or 0, d["threshold"]))
    return mapper, selected["threshold"], {
        "review_count": len(ids), "exact": exact, "selected": selected, "grid": grid,
        "reference": "Unreviewed assistant draft labels. Agreement only.",
    }


def prepare_features(split, raw_rows, excluded, lexicon, mapper, threshold, minilm=None):
    """Use the split's own cutoff and supplied raw terms, including during a future refit."""
    cutoff = CUTOFFS[split.name]
    reviews = eligible_reviews(split.history_rows, cutoff, excluded)
    positive, negative = history_edges(split.history_rows, cutoff, excluded, CONFIG["history_gamma"])
    lex = extract(
        reviews.values(), AspectMatcher(lexicon), LexiconSentiment(lexicon),
        {"include_overall": False}, "phase2_lexicon", include_overall=False,
    )
    allowed = [row for row in raw_rows if str(row["review_id"]) in reviews]
    semantic, mapping = map_terms(allowed, mapper.similarities(allowed), threshold, mapper.aspects)
    features = {}
    for name, records in (("lexicon", lex), ("deberta_semantic", semantic)):
        profiles = aspect_profiles(reviews, records, mapper.aspects, CONFIG["shrinkage"])
        for label, dual in (("net10", False), ("praise_complaint20", True)):
            features[f"{name}_{label}"] = list(aspect_features(
                split, profiles, positive, negative, dual=dual, negative_weight=CONFIG["negative_weight"],
                own_prior=CONFIG["own_prior"], own_cap=CONFIG["own_cap"],
            ))
    vector_options = content_vectors(reviews, split.warm_items, CONFIG["content_dimensions"])
    if minilm is not None:
        vector_options["minilm"] = dense_content_vectors(reviews, split.warm_items, minilm)
    for dimension, items in vector_options.items():
        rows = list(content_features(split, items, positive, negative))
        for row in rows:
            pos, neg = row["content_sim_pos"], row["content_sim_neg"]
            row["content_pos_minus_neg"] = None if pos is None else pos - CONFIG["negative_weight"] * (neg or 0)
        features[f"content_{dimension}"] = rows
    return features, mapping | {
        "eligible_text_reviews": len(reviews), "eligible_text_items": len({r["item_id"] for r in reviews.values()}),
        "reviews_with_raw_terms": len({r["review_id"] for r in allowed}),
        "exclusion_ids": len(excluded), "history_rows": len(split.history_rows),
    }


def item_only_reference(split):
    saved = read_json(OLD_PROFILES)
    return {
        item: 0.5 + 0.5 * sum(
            prior * saved["item_profiles"].get(item, {}).get(aspect, 0.0)
            for aspect, prior in saved["aspect_prior"].items()
        ) for item in split.warm_items
    }


def export_features(split, features, validation, item_only):
    matrices, diagnostics = {}, {}
    for method, rows in features.items():
        fieldnames = list(rows[0])
        with (OUTPUT / f"features_{method}.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        fields = ASPECT_FIELDS if not method.startswith("content_") else (
            "content_sim_pos", "content_sim_neg", "content_pos_minus_neg",
        )
        diagnostics[method] = {}
        for field in fields:
            pairs = {}
            for row in rows:
                value = row[field]
                if value is not None and not math.isfinite(value):
                    raise ValueError(f"Non-finite {method}/{field}")
                pairs[row["user_id"], row["item_id"]] = math.nan if value is None else value
            matrices[method, field] = validation.matrix(lambda user, item: pairs[user, item])
            diagnostics[method][field] = {
                "coverage": coverage(rows, field, split.candidates_by_user),
                "spearman_vs_item_only": median_spearman(rows, field, item_only),
            }
        if method.startswith("content_"):
            diagnostics[method]["negative_coverage_note"] = "Users without negative edges have a defined zero."
    return matrices, diagnostics


def score_comparison(before, after, groups):
    base = [run["per_user"] for run in before]
    combined = [run["per_user"] for run in after]
    subgroups = {}
    for name in GROUPS:
        def subset(runs):
            return [[row for row in run if groups[row["user_id"]] == name] for run in runs]

        old, new = subset(base), subset(combined)
        subgroups[name] = {
            "users": len(old[0]), "paired": paired_bootstrap(old, new, list(METRICS)),
        }
    return {
        "baseline_metrics": scores_mean(before), "metrics": scores_mean(after),
        "paired": paired_bootstrap(base, combined, list(METRICS)), "subgroups": subgroups,
    }


def verify_parity(runs, registered):
    for run, reference in zip(runs, registered["per_run"], strict=True):
        if any(not math.isclose(run["metrics"][k], reference["metrics"][k], abs_tol=1e-10) for k in METRICS):
            raise ValueError(f"Phase 1 baseline parity failed: {run['metrics']} != {reference['metrics']}")


def fusion_experiments(split, validation, matrices, phase1):
    history = WeightedHistory.from_split(split, CUTOFFS["validation"])
    degree = Counter(item for _, item in split.positive_edges)
    groups = {user: group_for(degree[next(iter(items))]) for user, items in split.targets_by_user.items()}
    baseline = {
        "RP3Beta": [validation.matrix(RP3Beta(history.graph, history.matrix(0.5), 0.2).score)],
        "LightGCN v2 negatives": [
            validation.matrix(scorer) for _, scorer in bpr_negative_runs(split, history, 0.0)
        ],
    }
    content_names = [f"content_{dimension}" for dimension in CONFIG["content_dimensions"]]
    signals = {
        f"{name}/{field}": {name: matrix}
        for (name, field), matrix in matrices.items() if field in ASPECT_FIELDS
    }
    for field in ("content_sim_pos", "content_sim_neg", "content_pos_minus_neg"):
        direction = -1 if field == "content_sim_neg" else 1
        signals[f"review_content/{field}"] = {name: direction * matrices[name, field] for name in content_names}
        if ("content_minilm", field) in matrices:
            signals[f"review_content_minilm/{field}"] = {"content_minilm": direction * matrices["content_minilm", field]}

    results, ranks = {}, {}
    for backbone, base_matrices in baseline.items():
        before = [validation.evaluate(matrix) for matrix in base_matrices]
        verify_parity(before, phase1["models"][backbone])
        ranks[backbone] = {"baseline": [run["per_user"] for run in before], "signals": {}}
        results[backbone] = {}
        for name, options in signals.items():
            print(f"Validation fusion {backbone} / {name}", flush=True)
            folds, after = validation.cross_validate(base_matrices, options, CONFIG["alphas"])
            results[backbone][name] = score_comparison(before, after, groups) | {"folds": folds}
            ranks[backbone]["signals"][name] = [run["per_user"] for run in after]
    return results, ranks, groups


def main():
    from phase2_report import render

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    parser.add_argument("--download-minilm", action="store_true", help="Enable retrieval of MiniLM model weights")
    args = parser.parse_args()
    start = perf_counter()
    torch.set_num_threads(1)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    phase1, phase1_hash = approved_phase1()
    supplement_path = OUTPUT / "lightgcn_supplement.json"
    supplement = read_json(supplement_path)
    if supplement["phase1_metrics_sha256"] != phase1_hash or supplement["split"] != "validation":
        raise ValueError("Mismatched Phase 1 supplement")
    split = load_ranking_split(DATASET, "validation", MANIFEST)
    excluded = target_review_ids(DATASET)
    minilm, backend = load_minilm(allow_download=args.download_minilm)
    print(f"MiniLM availability: {backend}", flush=True)
    if args.download_minilm and minilm is None:
        raise RuntimeError("MiniLM could not load on the internet-enabled Kaggle runtime")
    lexicon = read_json(LEXICON)
    mapper, threshold, development = calibrate_mapper(lexicon, minilm, excluded)
    features, mapping = prepare_features(split, read_jsonl(RAW), excluded, lexicon, mapper, threshold, minilm)
    validation = ValidationFusion(split, CONFIG["folds"])
    matrices, diagnostics = export_features(split, features, validation, item_only_reference(split))
    fusion, ranks, groups = fusion_experiments(split, validation, matrices, phase1)
    first = next(iter(fusion["LightGCN v2 negatives"].values()))
    supplement_comparison = paired_bootstrap(
        ranks["LightGCN v2 negatives"]["baseline"], [run["per_user"] for run in supplement["runs"]],
        list(METRICS),
    )
    metrics = {
        "provenance": {
            "split": split.name, "source_commit": args.source_commit, "torch": torch.__version__,
            "python": platform.python_version(), "evaluation_manifest_sha256": split.evaluation_manifest_sha256,
            "split_manifest_sha256": sha256(DATASET / "split_manifest.json"),
            "input_sha256": {str(path.relative_to(ROOT)): sha256(path) for path in (
                RAW, DEV / "raw_predictions.jsonl", DEV / "assistant_development_labels.csv",
                LEXICON, OLD_PROFILES, supplement_path,
            )},
            "phase1_metrics_sha256": phase1_hash,
            "users": len(validation.users), "candidate_pairs": sum(map(len, validation.candidates)),
            "seconds": perf_counter() - start,
        },
        "supplement": {
            "gamma_0.5": supplement["non_softmax_configurations"][SUPPLEMENT_NAME],
            "gamma_0_ndcg_at_20": first["baseline_metrics"][OBJECTIVE],
            "winner": supplement["phase3_neural_backbone"], "paired_vs_gamma_0": supplement_comparison,
        },
        "mapping": {
            "backend": backend | {"name": "MiniLM" if minilm is not None else "word and character TF-IDF"},
            "selected_threshold": threshold, "validation": mapping, "development": development,
        },
        "diagnostics": diagnostics, "fusion": fusion, "subgroup_users": Counter(groups.values()),
    }
    for name, payload in (
        ("metrics.json", metrics), ("config.json", CONFIG),
        ("per_user_ranks.json", {"seeds": SEEDS, "folds": validation.fold_by_user, "ranks": ranks}),
    ):
        (OUTPUT / name).write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    (OUTPUT / "report.md").write_text(render(metrics), encoding="utf-8")
    print(f"Validation complete in {metrics['provenance']['seconds']:.1f} seconds", flush=True)


if __name__ == "__main__":
    main()
