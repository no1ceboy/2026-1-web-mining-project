"""Run the shared Popularity baseline on the history-sampling dataset."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from webmining.evaluation import evaluate_popularity, load_ranking_split  # noqa: E402


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(ROOT),
            stderr=subprocess.DEVNULL,
            text=True,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def _rel_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dataset-dir",
        type=Path,
        default=ROOT / "outputs/steam_history_v3",
        help="Directory containing the versioned history-sampling artifacts.",
    )
    parser.add_argument(
        "--evaluation-manifest",
        type=Path,
        default=None,
        help="Optional approved/provisional evaluation manifest JSON overriding legacy gate flags.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output JSON path (default: <dataset-dir>/popularity_baseline_pilot.json).",
    )
    parser.add_argument(
        "--include-per-user",
        action="store_true",
        help="Include per-user ranks/metrics directly in --output when --per-user-output is not set.",
    )
    parser.add_argument(
        "--per-user-output",
        type=Path,
        default=None,
        help="Optional separate JSON path for per-user evaluation records.",
    )
    parser.add_argument(
        "--pilot-smoke",
        action="store_true",
        help="Allow metrics when the registered sampling planning gate has not passed; label them smoke-only.",
    )
    parser.add_argument("--ks", nargs="+", type=int, default=[10, 20])
    args = parser.parse_args()

    started = perf_counter()
    validation = load_ranking_split(
        args.dataset_dir, "validation", evaluation_manifest=args.evaluation_manifest
    )
    test = load_ranking_split(
        args.dataset_dir, "test", evaluation_manifest=args.evaluation_manifest
    )
    gate_passed = validation.planning_gate_passed and test.planning_gate_passed
    if not gate_passed and not args.pilot_smoke:
        parser.error(
            "The registered sampling planning gate has not passed. "
            "Use --pilot-smoke only for evaluator verification, not model claims."
        )

    want_per_user = args.include_per_user or (args.per_user_output is not None)
    val_eval = evaluate_popularity(validation, args.ks, include_per_user=want_per_user)
    test_eval = evaluate_popularity(test, args.ks, include_per_user=want_per_user)
    elapsed = round(perf_counter() - started, 6)

    if args.evaluation_manifest is not None and gate_passed:
        result_status = (
            "approved_team_plan"
            if validation.split_contract_status.startswith("approved")
            else "provisional_team_plan_gate_passed"
        )
    else:
        result_status = "preliminary" if gate_passed else "pilot_smoke_only"

    split_manifest_path = args.dataset_dir / "split_manifest.json"
    split_sha = hashlib.sha256(split_manifest_path.read_bytes()).hexdigest()
    output = args.output or (args.dataset_dir / "popularity_baseline_pilot.json")

    if args.per_user_output is not None:
        per_user_payload = {
            "model": "Popularity (positive training-edge count)",
            "dataset_dir": _rel_path(args.dataset_dir),
            "dataset_version": validation.dataset_version,
            "evaluation_version": validation.evaluation_version,
            "split_manifest_sha256": split_sha,
            "evaluation_manifest_sha256": validation.evaluation_manifest_sha256,
            "git_commit": _git_commit(),
            "ks": args.ks,
            "validation": val_eval.pop("per_user", []),
            "test": test_eval.pop("per_user", []),
        }
        args.per_user_output.parent.mkdir(parents=True, exist_ok=True)
        args.per_user_output.write_text(
            json.dumps(per_user_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )

    payload = {
        "dataset_dir": _rel_path(args.dataset_dir),
        "dataset_version": validation.dataset_version,
        "evaluation_version": validation.evaluation_version,
        "split_contract_status": validation.split_contract_status,
        "split_manifest_sha256": split_sha,
        "evaluation_manifest_sha256": validation.evaluation_manifest_sha256,
        "planning_gate_passed": gate_passed,
        "result_status": result_status,
        "git_commit": _git_commit(),
        "command": " ".join(sys.argv),
        "runtime_environment": {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "cpu": platform.processor() or platform.machine(),
            "logical_cpus": os.cpu_count(),
        },
        "runtime_seconds": elapsed,
        "output_path": _rel_path(output),
        "per_user_output_path": _rel_path(args.per_user_output) if args.per_user_output else None,
        "interpretation": (
            "This run verifies metric and ranking plumbing on the current small cohort. "
            "Do not interpret it as evidence that one recommender is better."
            if not gate_passed
            else "Report only alongside the complete evaluation protocol and coverage diagnostics."
        ),
        "validation": val_eval,
        "test": test_eval,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "output": str(output),
        "per_user_output": str(args.per_user_output) if args.per_user_output else None,
        "result_status": payload["result_status"],
        "validation": payload["validation"]["metrics"],
        "test": payload["test"]["metrics"],
        "validation_users": payload["validation"]["target_users"],
        "test_users": payload["test"]["target_users"],
        "runtime_seconds": elapsed,
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
