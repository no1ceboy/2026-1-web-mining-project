"""Single validation supplement for the approved Phase 1 CF benchmark."""

from __future__ import annotations

import argparse
from time import perf_counter

from run_phase1_cf_experiments import (
    BASE_CONFIG, DATASET, MANIFEST, METRICS, OBJECTIVE, PHASE_CONFIG, ROOT, SEEDS,
    LightGCNConfig, LightGCNv2, WeightedHistory, evaluate_ranker, load_ranking_split,
    read_json, scores_mean, sha256, torch,
)

OUTPUT = ROOT / "outputs/experiments/phase2_opinion_upgrade"
VALIDATION_CUTOFF = 1704067200
APPROVED = "3b3298cef564acc9f3301841cfe871b065538c2f"
SUPPLEMENT_NAME = "LightGCN v2 decay 0.5 + negatives"


def bpr_negative_runs(split, history, gamma):
    config = read_json(BASE_CONFIG)["lightgcn"]
    phase = read_json(PHASE_CONFIG)
    weights = history.matrix(gamma) if gamma else None
    for seed in SEEDS:
        print(f"LightGCN BPR + negatives, 10 epochs, gamma={gamma}, seed={seed}", flush=True)
        model = LightGCNv2(
            history.graph, LightGCNConfig(**(config | {"seed": seed, "epochs": 10})),
            edge_weights=weights, hard_negative_weight=phase["hard_negative_weight"],
            hard_negative_margin=phase["hard_negative_margin"],
        )
        for checkpoint, _ in model.fit_checkpoints(
            split.seen_items_by_user, history.negative_items_by_user, (10,),
        ):
            if checkpoint != 10:
                raise RuntimeError("Unexpected checkpoint")
            yield seed, model.make_scorer()


def approved_phase1():
    path = ROOT / "outputs/experiments/phase1_cf_upgrade/metrics.json"
    phase1 = read_json(path)
    provenance = phase1["provenance"]
    if provenance["split"] != "validation" or provenance["commit"] != APPROVED:
        raise ValueError("Expected the approved Phase 1 validation")
    if provenance["evaluation_manifest_sha256"] != sha256(MANIFEST):
        raise ValueError("Phase 1 chose models with a different evaluation manifest")
    return phase1, sha256(path)


def main():
    import json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", required=True)
    args = parser.parse_args()
    start = perf_counter()
    torch.set_num_threads(1)
    phase1, anchor_hash = approved_phase1()
    parameters = {"tau": None, "gamma": 0.5, "explicit_negatives": True, "epochs": 10}
    selected = {
        name: {"parameters": model["parameters"], "metrics": model["metrics"]}
        for name, model in phase1["models"].items()
        if name.startswith("LightGCN") and model["parameters"].get("tau") is None
    }
    prior = next(
        (model for model in phase1["models"].values() if model["parameters"] == parameters), None,
    )
    split = load_ranking_split(DATASET, "validation", MANIFEST)
    if prior is None:
        history = WeightedHistory.from_split(split, VALIDATION_CUTOFF)
        runs = [
            evaluate_ranker(split, scorer, include_per_user=True) | {"seed": seed}
            for seed, scorer in bpr_negative_runs(split, history, 0.5)
        ]
        metrics = scores_mean(runs)
    else:
        runs = prior["per_run"]
        metrics = prior["metrics"]
    selected[SUPPLEMENT_NAME] = {"parameters": parameters, "metrics": metrics}
    winner = max(selected, key=lambda name: selected[name]["metrics"][OBJECTIVE])
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result = {
        "split": "validation", "source_commit": args.source_commit,
        "evaluation_manifest_sha256": split.evaluation_manifest_sha256,
        "phase1_metrics_sha256": anchor_hash,
        "seeds": list(SEEDS), "reused_approved_result": prior is not None,
        "torch": torch.__version__, "seconds": perf_counter() - start,
        "runs": runs, "non_softmax_configurations": selected, "phase3_neural_backbone": winner,
    }
    (OUTPUT / "lightgcn_supplement.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8",
    )
    print(f"Supplement NDCG@20: {metrics[OBJECTIVE]:.8f}, Phase 3 neural backbone: {winner}", flush=True)


if __name__ == "__main__":
    main()

