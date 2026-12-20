"""Run the Snapshot 2 validation-only CF upgrade benchmark."""

from __future__ import annotations

from collections import Counter
import argparse
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import platform
import re
from statistics import fmean, stdev
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import torch

from models.lightgcn import LightGCN, LightGCNConfig
from models.lightgcn_v2 import LightGCNv2
from models.opinion_fusion import paired_bootstrap
from models.ppr import PersonalizedPageRank
from models.shallow_cf import EASE, RP3Beta, RecencyPopularity
from models.weighted_history import WeightedHistory
from webmining.evaluation import evaluate_ranker, load_ranking_split, popularity_scores, read_json
from run_graph_models import cpu_description

DATASET = ROOT / "outputs/steam_history_reserve_handoff_20261209"
REGISTERED = ROOT / "outputs/evaluation_v2_reserve_20261211"
MANIFEST = REGISTERED / "evaluation_manifest.json"
BASE_CONFIG = ROOT / "configs/graph_models_reserve_benchmark.json"
PHASE_CONFIG = ROOT / "configs/phase1_cf_upgrade.json"
OUTPUT = ROOT / "outputs/experiments/phase1_cf_upgrade"
SEEDS = (2026, 2027, 2028)
METRICS = ("recall_at_10", "recall_at_20", "ndcg_at_10", "ndcg_at_20")
OBJECTIVE = "ndcg_at_20"
GROUPS = ("<=50", "51-100", ">100")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(name: str, data: dict) -> None:
    (OUTPUT / name).write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def scores_mean(runs: list[dict]) -> dict:
    return {key: fmean(run["metrics"][key] for run in runs) for key in METRICS}


def group_for(degree: int) -> str:
    if degree <= 50:
        return GROUPS[0]
    return GROUPS[1] if degree <= 100 else GROUPS[2]


def experiment(split, history, base_config, phase):
    """Tune against shared validation candidates and retain only selected ranks."""
    graph = history.graph
    weights = {gamma: history.matrix(gamma) for gamma in phase["gamma"]}
    selected, sweeps = {}, {}

    def measure(scorer):
        start = perf_counter()
        result = evaluate_ranker(split, scorer, ks=base_config["ks"], include_per_user=True)
        return result | {"measurement_seconds": perf_counter() - start}

    def record(name, parameters, runs, runtime):
        return {
            "model": name, "parameters": parameters, "metrics": scores_mean(runs),
            "per_run": runs, "runtime_seconds": runtime,
        }

    def deterministic_trial(name, parameters, factory):
        start = perf_counter()
        result = measure(factory())
        return record(name, parameters, [result], perf_counter() - start)

    def choose(name, trials):
        # Stable order provides the tie break: earlier checkpoint, then earlier grid entry.
        best = max(trials, key=lambda run: run["metrics"][OBJECTIVE])
        sweeps[name] = [
            {
                **{key: trial[key] for key in ("parameters", "metrics", "runtime_seconds")},
                "per_run_metrics": [
                    {"seed": run.get("seed"), "metrics": run["metrics"]} for run in trial["per_run"]
                ],
            }
            for trial in trials
        ]
        selected[name] = best
        return best

    counts = popularity_scores(split)
    selected["Popularity"] = deterministic_trial("Popularity", {}, lambda: lambda _u, i: counts.get(i, 0))
    selected["PPR"] = deterministic_trial(
        "PPR", base_config["ppr"], lambda: PersonalizedPageRank(graph, **base_config["ppr"]).score,
    )
    print("Validation grids: RecencyPopularity, EASE and RP3Beta", flush=True)
    name = "RecencyPopularity"
    choose(name, [
        deterministic_trial(name, {"gamma": gamma}, lambda: RecencyPopularity(graph, matrix).score)
        for gamma, matrix in weights.items()
    ])
    name = "EASE"
    ease_trials = [
        deterministic_trial(name, {"gamma": gamma, "lambda": penalty},
                            lambda: EASE(graph, matrix, penalty).score)
        for gamma, matrix in weights.items() for penalty in phase["ease_lambda"]
    ]
    choose(name, ease_trials)
    choose("EASE binary", [trial for trial in ease_trials if trial["parameters"]["gamma"] == 0.0])

    name = "RP3Beta"
    walk_trials = [
        deterministic_trial(name, {"gamma": gamma, "beta": beta},
                            lambda: RP3Beta(graph, matrix, beta).score)
        for gamma, matrix in weights.items() for beta in phase["rp3beta_beta"]
    ]
    choose(name, walk_trials)
    choose("RP3Beta binary", [trial for trial in walk_trials if trial["parameters"]["gamma"] == 0.0])

    reference = read_json(REGISTERED / "graph_models/graph_metrics.json")
    if reference["evaluation_manifest_sha256"] != split.evaluation_manifest_sha256:
        raise RuntimeError("Expected the exact evaluation manifest of the registered LightGCN run")
    if sha256(DATASET / "split_manifest.json") != reference["split_manifest_sha256"]:
        raise RuntimeError("Expected the exact registered split manifest")
    start = perf_counter()
    baseline_runs = []
    for seed, previous in zip(SEEDS, reference["splits"]["validation"]["models"]["lightgcn"]["runs"], strict=True):
        print(f"Original LightGCN, seed {seed}", flush=True)
        model = LightGCN(graph, LightGCNConfig(**(base_config["lightgcn"] | {"seed": seed})))
        training = model.fit(split.seen_items_by_user)
        result = measure(model.make_scorer()) | {"seed": seed, "training": training}
        if previous["seed"] != seed or any(
            not math.isclose(result["metrics"][key], previous["metrics"][key], abs_tol=1e-10)
            for key in METRICS
        ):
            raise RuntimeError(f"LightGCN baseline parity failed for seed {seed}")
        baseline_runs.append(result)
    selected["LightGCN original"] = record(
        "LightGCN original", base_config["lightgcn"] | {"seeds": list(SEEDS)},
        baseline_runs, perf_counter() - start,
    )

    checkpoints = tuple(phase["epochs"])
    fitted = {}

    def graph_trials(name, temperature=None, gamma=0.0, hard=False):
        key = temperature, gamma, hard
        if key in fitted:
            return fitted[key]
        print(f"{name}: tau={temperature}, gamma={gamma}, hard={hard}", flush=True)
        runs = {epoch: [] for epoch in checkpoints}
        runtime = Counter()
        for seed in SEEDS:
            start = perf_counter()
            config = LightGCNConfig(**(base_config["lightgcn"] | {"seed": seed, "epochs": max(checkpoints)}))
            model = LightGCNv2(
                graph, config, temperature=temperature, edge_weights=weights[gamma] if gamma else None,
                hard_negative_weight=phase["hard_negative_weight"] if hard else 0.0,
                hard_negative_margin=phase["hard_negative_margin"],
            )
            training = model.fit_checkpoints(split.seen_items_by_user, history.negative_items_by_user, checkpoints)
            cumulative = 0.0
            for epoch, details in training:
                cumulative += perf_counter() - start
                result = measure(model.make_scorer()) | {"seed": seed, "training": details}
                runtime[epoch] += cumulative + result["measurement_seconds"]
                runs[epoch].append(result)
                start = perf_counter()
        fitted[key] = [
            record(name, {"tau": temperature, "gamma": gamma, "explicit_negatives": hard, "epochs": epoch},
                   runs[epoch], runtime[epoch])
            for epoch in checkpoints
        ]
        return fitted[key]

    name = "LightGCN v2 softmax"
    softmax = choose(name, [
        trial for tau in phase["softmax_temperature"] for trial in graph_trials(name, temperature=tau)
    ])
    tau = softmax["parameters"]["tau"]
    name = "LightGCN v2 softmax + decay"
    decay_trials = [trial for gamma in weights for trial in graph_trials(name, temperature=tau, gamma=gamma)]
    choose("LightGCN v2 gamma grid", decay_trials)
    del selected["LightGCN v2 gamma grid"]
    # The named decay ablations require a strictly positive gamma. Gamma zero is retained as a control.
    gamma = choose(name, [trial for trial in decay_trials if trial["parameters"]["gamma"] > 0])["parameters"]["gamma"]

    for name, temperature, weight, hard in (
        ("LightGCN v2 BPR", None, 0.0, False),
        ("LightGCN v2 decay", None, gamma, False),
        ("LightGCN v2 negatives", None, 0.0, True),
        ("LightGCN v2 decay + negatives", None, gamma, True),
        ("LightGCN v2 softmax + negatives", tau, 0.0, True),
        ("LightGCN v2 full", tau, gamma, True),
    ):
        choose(name, graph_trials(name, temperature, weight, hard))
    return selected, sweeps


def summarize(split, selected):
    baseline = selected["LightGCN original"]["per_run"]
    degree = Counter(item for _, item in split.positive_edges)
    user_group = {}
    for user, items in split.targets_by_user.items():
        item, = items
        user_group[user] = group_for(degree[item])
    group_counts = Counter(user_group.values())

    summaries, ranks = {}, {}
    for name, trial in selected.items():
        runs = trial["per_run"]
        rows = [result["per_user"] for result in runs]
        paired_rows = rows * len(SEEDS) if len(rows) == 1 else rows
        reference = [result["per_user"] for result in baseline]
        summaries[name] = {
            key: trial[key] for key in ("parameters", "metrics", "runtime_seconds")
        }
        summaries[name]["per_run"] = [
            {key: value for key, value in run.items() if key != "per_user"} for run in runs
        ]
        if len(rows) > 1:
            summaries[name]["sd_across_seeds"] = {
                key: stdev(run["metrics"][key] for run in runs) for key in METRICS
            }
        summaries[name]["paired_vs_original"] = paired_bootstrap(reference, paired_rows, list(METRICS))
        subgroups = {}
        for group in GROUPS:
            if not group_counts[group]:
                continue
            left = [[row for row in seed if user_group[row["user_id"]] == group] for seed in reference]
            right = [[row for row in seed if user_group[row["user_id"]] == group] for seed in paired_rows]
            subgroups[group] = {
                "users": group_counts[group],
                "metrics": {key: fmean(row[key] for seed in right for row in seed) for key in METRICS},
                "paired_vs_original": paired_bootstrap(left, right, list(METRICS)),
            }
        summaries[name]["subgroups"] = subgroups
        ranks[name] = [{"seed": run.get("seed"), "users": run["per_user"]} for run in runs]
    return summaries, ranks, group_counts


def make_report(metrics: dict) -> str:
    models = metrics["models"]
    best = max(models, key=lambda name: models[name]["metrics"][OBJECTIVE])
    delta = models[best]["paired_vs_original"]["metrics"][OBJECTIVE]
    low, high = delta["ci95_percentile"]
    lines = [
        "# Phase 1 collaborative filtering upgrade",
        "",
        "Snapshot 2 validation only. The shared evaluator ranked the full unseen warm catalogue.",
        "All stochastic models used seeds 2026, 2027 and 2028.",
        f"Highest selected NDCG@20 was {models[best]['metrics'][OBJECTIVE]:.4f} for {best}.",
        f"The paired difference versus original LightGCN was {delta['mean_delta']:+.4f} "
        f"with a 95% interval of [{low:+.4f}, {high:+.4f}].",
        "",
        "| Model | Selected settings | Recall@10 | Recall@20 | NDCG@10 | NDCG@20 | Δ NDCG@20 (95% paired CI) |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for model, data in metrics["models"].items():
        delta = data["paired_vs_original"]["metrics"][OBJECTIVE]
        low, high = delta["ci95_percentile"]
        parameters = ", ".join(f"{key}={value}" for key, value in data["parameters"].items()
                               if key != "seeds")
        scores = " | ".join(f"{data['metrics'][key]:.4f}" for key in METRICS)
        lines.append(f"| {model} | {parameters} | {scores} | "
                     f"{delta['mean_delta']:+.4f} [{low:+.4f}, {high:+.4f}] |")
    lines.extend([
        "", "## Target-game popularity subgroups", "",
        "| Model | Group | Users | Recall@20 | NDCG@20 | Δ NDCG@20 (95% paired CI) |",
        "| --- | --- | ---: | ---: | ---: | --- |",
    ])
    for model, data in metrics["models"].items():
        for group, result in data["subgroups"].items():
            delta = result["paired_vs_original"]["metrics"][OBJECTIVE]
            low, high = delta["ci95_percentile"]
            lines.append(f"| {model} | {group} | {result['users']} | {result['metrics']['recall_at_20']:.4f} | "
                         f"{result['metrics'][OBJECTIVE]:.4f} | {delta['mean_delta']:+.4f} [{low:+.4f}, {high:+.4f}] |")
    lines.extend([
        "", "## Protocol", "",
        "- EASE jointly searched lambda and gamma. RP3Beta jointly searched beta and gamma. Binary rows select gamma zero.",
        "- LightGCN v2 first selected tau and epoch on softmax alone, then searched gamma with tau fixed.",
        "  Decay-enabled ablations use the best positive gamma. The gamma-zero control is included in the grid.",
        "  All ablation cells select checkpoints on validation with the same three seeds and reuse the selected tau and gamma.",
        "- Explicit negatives are warm games with historical negative reviews. Their pairwise hinge penalty uses the positive anchor.",
        "  Training uses interaction availability. The shared evaluator uses every seen review to screen recommendation candidates.",
        "- The paired bootstrap uses 2,000 user resamples and differences averaged over matched seeds.",
        "  The intervals describe selected configurations on the tuning split. Independent testing is needed for confirmation.",
        "", f"Code commit `{metrics['provenance']['commit']}`.", "",
        f"Evaluation manifest SHA-256 `{metrics['provenance']['evaluation_manifest_sha256']}`.", "",
        f"Total runtime {metrics['provenance']['runtime_seconds']:.1f} seconds.", "",
        "The JSON contains all trials, selected metrics, and provenance. The separate rank JSON records each selected model and seed.",
    ])
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-commit", help="Commit of an exported source bundle without Git metadata")
    args = parser.parse_args()
    if args.source_commit and not re.fullmatch(r"[a-f0-9]{40}", args.source_commit):
        parser.error("--source-commit expects a full Git commit SHA")
    commit = args.source_commit
    if commit is None:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()

    start = perf_counter()
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    base_config = read_json(BASE_CONFIG)
    phase = read_json(PHASE_CONFIG)
    if tuple(base_config["lightgcn_seeds"]) != SEEDS or base_config["ks"] != [10, 20]:
        raise RuntimeError("Expected the registered seeds and metric cutoffs")
    split = load_ranking_split(DATASET, "validation", evaluation_manifest=MANIFEST)
    counts = [len(items) for items in split.candidates_by_user.values()]
    if not split.planning_gate_passed or (len(counts), min(counts), max(counts)) != (565, 72, 96):
        raise RuntimeError("Snapshot 2 validation coverage differs from the registered benchmark")
    cutoff = read_json(MANIFEST)["cutoffs_utc"]["validation_cutoff_utc"]
    history = WeightedHistory.from_split(split, datetime.fromisoformat(cutoff.replace("Z", "+00:00")).timestamp())
    selected, sweeps = experiment(split, history, base_config, phase)
    models, ranks, groups = summarize(split, selected)
    code_paths = [
        Path(__file__), ROOT / "src/models/weighted_history.py", ROOT / "src/models/shallow_cf.py",
        ROOT / "src/models/lightgcn_v2.py", ROOT / "src/webmining/evaluation.py",
    ]
    provenance = {
        "commit": commit, "dataset_version": split.dataset_version,
        "evaluation_version": split.evaluation_version,
        "evaluation_manifest_sha256": split.evaluation_manifest_sha256,
        "split_manifest_sha256": sha256(DATASET / "split_manifest.json"),
        "cutoff_utc": cutoff, "split": "validation", "validation_users": len(counts),
        "candidate_count_range": [min(counts), max(counts)], "stochastic_seeds": list(SEEDS),
        "code_sha256": {path.relative_to(ROOT).as_posix(): sha256(path) for path in code_paths},
        "platform": platform.platform(), "cpu": cpu_description(),
        "python": platform.python_version(), "torch": str(torch.__version__),
        "torch_threads": torch.get_num_threads(), "runtime_seconds": perf_counter() - start,
    }
    payload = {"provenance": provenance, "models": models, "validation_grid": sweeps, "subgroup_users": dict(groups)}
    OUTPUT.mkdir(parents=True, exist_ok=True)
    write_json("metrics.json", payload)
    write_json("config.json", {"registered_graph": base_config, "phase1": phase})
    write_json("per_user_ranks.json", {"provenance": provenance, "models": ranks})
    report = make_report(payload)
    (OUTPUT / "report.md").write_text(report, encoding="utf-8")
    print(report.split("## Target-game popularity subgroups", maxsplit=1)[0], flush=True)


if __name__ == "__main__":
    main()
