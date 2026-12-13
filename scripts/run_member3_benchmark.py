"""Compare Popularity, PPR and matched-seed LightGCN on an audited snapshot."""

from __future__ import annotations

import argparse
import hashlib
import math
import os
from pathlib import Path
import platform
import shlex
from statistics import fmean, stdev
import sys
from time import perf_counter

from run_graph_models import ROOT, cpu_description, evaluate_models, write_coverage
from steam_crawler import write_json

from models.interaction_graph import InteractionGraph
from models.lightgcn import LightGCN, LightGCNConfig
from models.opinion_fusion import (
    ALPHAS, coverage, covered_split, fusion_scorer, load_opinions,
    normalized_scores, paired_bootstrap,
)
from webmining.evaluation import evaluate_ranker, load_ranking_split, read_json

import torch


def aggregate(runs: list[dict]) -> dict:
    summary = {}
    for key in runs[0]["metrics"]:
        values = [run["metrics"][key] for run in runs]
        summary[key] = {"mean": fmean(values), "sd_across_seeds": stdev(values) if len(values) > 1 else None}
    return summary


def lightgcn_runs(split, graph, config, seeds, opinions, alpha):
    base_runs, fused_runs = [], []
    selection = {weight: [] for weight in ALPHAS} if opinions is not None and alpha is None else None
    subset = covered_split(split, opinions) if opinions else None
    covered_base, covered_fused = [], []
    for seed in seeds:
        print(f"{split.name}: LightGCN seed {seed}", flush=True)
        start = perf_counter()
        model = LightGCN(graph, LightGCNConfig(**{**config["lightgcn"], "seed": seed}))
        training = model.fit(split.seen_items_by_user)
        trained = perf_counter()
        base = model.make_scorer()
        kwargs = {"ks": config["ks"], "include_per_user": True}
        base_result = evaluate_ranker(split, base, **kwargs)
        base_result.update(
            seed=seed, training=training,
            runtime_seconds={"train": trained - start, "rank_and_evaluate": perf_counter() - trained},
        )
        base_runs.append(base_result)
        if opinions is None:
            continue

        normalized = normalized_scores(split, base)
        if selection is not None:
            for weight in selection:
                score = fusion_scorer(base, normalized, opinions, weight)
                result = evaluate_ranker(split, score, **kwargs)
                if weight == 0 and result["per_user"] != base_result["per_user"]:
                    raise AssertionError("Alpha zero changed plain LightGCN rankings")
                result["seed"] = seed
                selection[weight].append(result)
        else:
            begin = perf_counter()
            combined = fusion_scorer(base, normalized, opinions, alpha)
            result = evaluate_ranker(split, combined, **kwargs)
            result.update(seed=seed, runtime_seconds={"rank_and_evaluate": perf_counter() - begin})
            fused_runs.append(result)
            if subset is not None:
                covered_base.append(evaluate_ranker(subset, base, **kwargs))
                covered_fused.append(evaluate_ranker(subset, combined, **kwargs))

    if selection is not None:
        scores = {weight: fmean(result["metrics"]["ndcg_at_20"] for result in runs)
                  for weight, runs in selection.items()}
        alpha = max(ALPHAS, key=lambda weight: (scores[weight], -weight))
        return base_runs, selection[alpha], alpha, scores, covered_base, covered_fused
    return base_runs, fused_runs, alpha, None, covered_base, covered_fused


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--evaluation-manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--input-commit", required=True, help="Git commit supplying the evaluator and dataset.")
    parser.add_argument("--opinion-dir", type=Path, help="Member 4 score CSVs and verified opinion_handoff.json.")
    parser.add_argument("--allow-unvalidated-opinions", action="store_true",
                        help="Run an exploratory comparison with human_validated=false scores.")
    args = parser.parse_args()
    if args.allow_unvalidated_opinions and not args.opinion_dir:
        parser.error("--allow-unvalidated-opinions requires --opinion-dir")

    opinion_handoff = read_json(args.opinion_dir / "opinion_handoff.json") if args.opinion_dir else None
    exploratory = opinion_handoff is not None and opinion_handoff["human_validated"] is False

    config = read_json(args.config)
    seeds = config["lightgcn_seeds"]
    if not seeds or len(set(seeds)) != len(seeds):
        parser.error("LightGCN seeds must be distinct")
    if 20 not in config["ks"]:
        parser.error("The evaluation configuration must include K=20")

    manifest = read_json(args.evaluation_manifest)
    splits = {
        name: load_ranking_split(args.dataset_dir, name, evaluation_manifest=args.evaluation_manifest)
        for name in ("validation", "test")
    }
    if not all(split.planning_gate_passed for split in splits.values()):
        parser.error("The registered benchmark gate has not passed.")
    graphs = {name: InteractionGraph(split.positive_edges) for name, split in splits.items()}
    validation = splits["validation"]
    digest = hashlib.sha256((args.dataset_dir / "split_manifest.json").read_bytes()).hexdigest()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_coverage(args.output_dir / "graph_coverage.md", validation.dataset_version, True, digest, splits, graphs)

    torch.set_num_threads(1)
    payload = {
        "dataset_version": validation.dataset_version,
        "evaluation_version": validation.evaluation_version,
        "split_manifest_sha256": digest,
        "evaluation_manifest_sha256": validation.evaluation_manifest_sha256,
        "split_contract_status": validation.split_contract_status,
        "result_status": "exploratory_unvalidated_opinion" if exploratory else (
            "approved_team_plan" if validation.split_contract_status.startswith("approved")
            else "provisional_team_plan_gate_passed"
        ),
        "human_verification_status": manifest.get("human_verification_status"),
        "input_commit": args.input_commit,
        "benchmark_script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "command": shlex.join(["python", *sys.argv]),
        "config": config,
        "runtime_environment": {
            "platform": platform.platform(), "python": platform.python_version(),
            "torch": str(torch.__version__), "torch_threads": torch.get_num_threads(),
            "device": "cpu", "cpu": cpu_description(), "logical_cpus": os.cpu_count(),
        },
        "opinion": {"status": "awaiting_validated_member4_scores"},
        "splits": {},
    }
    per_user = {name: {} for name in splits}
    alpha = None
    for name, split in splits.items():
        graph = graphs[name]
        print(f"{name}: shared Popularity and PPR", flush=True)
        opinions = load_opinions(
            args.opinion_dir, split, allow_unvalidated=args.allow_unvalidated_opinions
        ) if args.opinion_dir else None
        if name == "validation" and opinions == {}:
            raise ValueError("At least one validation candidate pair needs an opinion score")
        models = evaluate_models(split, graph, ("popularity", "ppr"), config, include_per_user=True)
        base, fused, alpha, grid, subset_base, subset_fused = lightgcn_runs(
            split, graph, config, seeds, opinions, alpha,
        )
        baseline = args.evaluation_manifest.parent / "popularity_baseline.json"
        if baseline.is_file():
            reference = read_json(baseline)
            if reference["split_manifest_sha256"] != digest:
                raise ValueError("Popularity reference uses a different split")
            assert all(math.isclose(models["popularity"]["metrics"][key], value, abs_tol=1e-12)
                       for key, value in reference[name]["metrics"].items())
        models["lightgcn"] = {"summary": aggregate(base), "runs": base}
        result = {"coverage": graph.coverage(), "models": models}
        if opinions is not None:
            if grid is not None:
                payload["opinion"] = {
                    "status": "exploratory_unvalidated_opinion" if exploratory else "evaluated_with_member4_scores",
                    "human_validated": opinion_handoff["human_validated"],
                    "source_commit": opinion_handoff.get("opinion_source_commit"),
                    "selected_alpha": alpha,
                    "opinion_handoff_sha256": hashlib.sha256(
                        (args.opinion_dir / "opinion_handoff.json").read_bytes()
                    ).hexdigest(),
                    "selection_metric": "mean validation NDCG@20 across matched seeds",
                    "validation_alpha_scores": grid,
                }
            models["lightgcn_opinion"] = {"summary": aggregate(fused), "runs": fused}
            result["opinion_coverage"] = coverage(split, opinions)
            if name == "test":
                keys = list(base[0]["metrics"])
                result["opinion_paired_test_bootstrap"] = paired_bootstrap(
                    [run["per_user"] for run in base], [run["per_user"] for run in fused], keys
                )
                if subset_base:
                    result["opinion_covered_users"] = {
                        "lightgcn": aggregate(subset_base), "lightgcn_opinion": aggregate(subset_fused),
                        "paired_bootstrap": paired_bootstrap(
                            [run["per_user"] for run in subset_base],
                            [run["per_user"] for run in subset_fused], keys,
                        ),
                    }

        per_user[name] = {key: models[key].pop("per_user") for key in ("popularity", "ppr")}
        per_user[name]["lightgcn"] = {run["seed"]: run.pop("per_user") for run in base}
        if fused:
            per_user[name]["lightgcn_opinion"] = {seed: run.pop("per_user") for seed, run in zip(seeds, fused, strict=True)}
        payload["splits"][name] = result

    write_json(args.output_dir / "graph_metrics.json", payload)
    write_json(args.output_dir / "graph_models_per_user.json", {
        "evaluation_manifest_sha256": payload["evaluation_manifest_sha256"],
        "split_manifest_sha256": digest, "result_status": payload["result_status"],
        "opinion": payload["opinion"], "splits": per_user,
    })
    print(f"Wrote graph-model results ({payload['result_status']}).")


if __name__ == "__main__":
    main()
