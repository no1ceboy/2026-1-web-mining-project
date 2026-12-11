"""Register an evaluation manifest for a verified Steam history snapshot."""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from webmining.evaluation import (  # noqa: E402
    DataContractError,
    _check_hash,
    load_ranking_split,
    read_json,
    read_jsonl,
)

TEAM_GATE_THRESHOLDS = {
    "cohort_users_min": 500,
    "validation_users_min": 100,
    "test_users_min": 100,
    "candidate_count_strictly_greater_than": 20,
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        return str(path)


def _inspect_spotcheck(csv_path: Path) -> dict:
    if not csv_path.is_file():
        return {
            "source_spotcheck_file": None,
            "source_spotcheck_completed_rows": 0,
            "source_spotcheck_total_rows": 0,
        }
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    completed = sum(
        bool((row.get("human_overall_outcome") or "").strip())
        for row in rows
    )
    return {
        "source_spotcheck_file": _rel_path(csv_path),
        "source_spotcheck_completed_rows": completed,
        "source_spotcheck_total_rows": len(rows),
    }


def register_manifest(
    dataset_dir: Path,
    output_path: Path,
    evaluation_version: str,
) -> dict:
    """Validate snapshot hashes, team-plan gate, opinion files, and write manifest."""
    split_manifest_path = dataset_dir / "split_manifest.json"
    sampling_audit_path = dataset_dir / "sampling_audit.json"
    sampling_manifest_path = dataset_dir / "sampling_manifest.json"
    snapshot_manifest_path = dataset_dir / "snapshot_manifest.json"

    for required_path in (split_manifest_path, sampling_audit_path, sampling_manifest_path):
        if not required_path.is_file():
            raise DataContractError(f"Missing required artifact: {required_path}")

    split_manifest = read_json(split_manifest_path)
    sampling_audit = read_json(sampling_audit_path)
    read_json(sampling_manifest_path)

    source_snapshot_sha256: str | None = None
    if snapshot_manifest_path.is_file():
        snapshot_manifest = read_json(snapshot_manifest_path)
        source_snapshot_sha256 = _sha256(snapshot_manifest_path)
        for filename, expected_sha in snapshot_manifest.get("files_sha256", {}).items():
            target_path = dataset_dir / filename
            if not target_path.is_file():
                raise DataContractError(f"Missing file listed in snapshot_manifest.json: {filename}")
            _check_hash(target_path, expected_sha)

    for filename, expected_sha in split_manifest.get("data_files_sha256", {}).items():
        target_path = dataset_dir / filename
        if not target_path.is_file():
            raise DataContractError(f"Missing file listed in split_manifest.json: {filename}")
        _check_hash(target_path, expected_sha)

    validation = load_ranking_split(dataset_dir, "validation")
    test = load_ranking_split(dataset_dir, "test")

    val_candidates = [len(c) for c in validation.candidates_by_user.values()]
    test_candidates = [len(c) for c in test.candidates_by_user.values()]
    cohort_user_ids = split_manifest.get("cohort_user_ids", [])
    cohort_users = len(cohort_user_ids)
    val_users = len(validation.candidates_by_user)
    test_users = len(test.candidates_by_user)
    min_val_cand = min(val_candidates) if val_candidates else 0
    min_test_cand = min(test_candidates) if test_candidates else 0

    gate_passed = (
        cohort_users >= TEAM_GATE_THRESHOLDS["cohort_users_min"]
        and val_users >= TEAM_GATE_THRESHOLDS["validation_users_min"]
        and test_users >= TEAM_GATE_THRESHOLDS["test_users_min"]
        and min_val_cand > TEAM_GATE_THRESHOLDS["candidate_count_strictly_greater_than"]
        and min_test_cand > TEAM_GATE_THRESHOLDS["candidate_count_strictly_greater_than"]
    )

    opinion_train_path = dataset_dir / "opinion_train_candidates.jsonl"
    opinion_refit_path = dataset_dir / "opinion_refit_candidates.jsonl"
    for op_path in (opinion_train_path, opinion_refit_path):
        if not op_path.is_file():
            raise DataContractError(f"Missing required opinion candidate export: {op_path}")

    opinion_train_rows = read_jsonl(opinion_train_path)
    opinion_refit_rows = read_jsonl(opinion_refit_path)
    val_target_ids = {row["review_id"] for row in validation.targets}
    test_target_ids = {row["review_id"] for row in test.targets}
    leaked_train = {row["review_id"] for row in opinion_train_rows} & (val_target_ids | test_target_ids)
    leaked_refit = {row["review_id"] for row in opinion_refit_rows} & test_target_ids
    if leaked_train or leaked_refit:
        raise DataContractError(
            f"Target review IDs leaked into opinion exports: train={len(leaked_train)}, refit={len(leaked_refit)}"
        )

    cohort_path = dataset_dir / "cohort_reviews.jsonl"
    quality_path = dataset_dir / "review_quality.jsonl"
    for req in (cohort_path, quality_path):
        if not req.is_file():
            raise DataContractError(f"Missing required cohort file: {req}")

    cohort_rows = read_jsonl(cohort_path)
    cohort_review_ids = [row["review_id"] for row in cohort_rows]
    dup_review_ids = len(cohort_review_ids) - len(set(cohort_review_ids))
    pair_labels: dict[tuple[str, str], list[bool]] = {}
    for row in cohort_rows:
        pair_labels.setdefault((row["user_id"], row["item_id"]), []).append(bool(row["positive_interaction"]))
    repeated_pairs = sum(len(v) > 1 for v in pair_labels.values())
    conflicting_pairs = sum(len(set(v)) > 1 for v in pair_labels.values())

    requests_path = dataset_dir / "sampling_requests.jsonl"
    http_attempts = len(read_jsonl(requests_path)) if requests_path.is_file() else sampling_audit.get("http_attempts")

    data_files_sha256 = dict(split_manifest.get("data_files_sha256", {}))
    for extra in (cohort_path, quality_path, opinion_train_path, opinion_refit_path):
        data_files_sha256[extra.name] = _sha256(extra)

    settings = split_manifest.get("settings", {})
    spotcheck = _inspect_spotcheck(dataset_dir / "source_spotcheck_template.csv")

    policy_obj = sampling_audit.get("collection_completion_policy", {})
    policy_version = policy_obj.get("version", "unknown")
    parent_policy_version = policy_obj.get("parent_collection_policy", {}).get("version")
    policy_note = (
        f"{policy_version} (parent: {parent_policy_version})"
        if parent_policy_version
        else policy_version
    )

    manifest = {
        "evaluation_version": evaluation_version,
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
        "status": "provisional_team_plan_pending_human_source_check_and_owner_signoff",
        "source_directory": _rel_path(dataset_dir),
        "source_dataset_version": sampling_audit.get("dataset_version", settings.get("dataset_version", "unknown")),
        "source_snapshot_sha256": source_snapshot_sha256,
        "source_split_sha256": _sha256(split_manifest_path),
        "data_files_sha256": dict(sorted(data_files_sha256.items())),
        "cutoffs_utc": {
            "observation_start_utc": settings.get("observation_start_utc"),
            "validation_cutoff_utc": settings.get("validation_cutoff_utc"),
            "test_cutoff_utc": settings.get("test_cutoff_utc"),
            "observation_end_utc": settings.get("observation_end_utc"),
        },
        "team_plan_gate": {
            **TEAM_GATE_THRESHOLDS,
            "actual_cohort_users": cohort_users,
            "actual_validation_users": val_users,
            "actual_test_users": test_users,
            "actual_validation_candidates_min": min_val_cand,
            "actual_validation_candidates_max": max(val_candidates) if val_candidates else 0,
            "actual_test_candidates_min": min_test_cand,
            "actual_test_candidates_max": max(test_candidates) if test_candidates else 0,
            "passed": gate_passed,
        },
        "cleaning_decision": {
            "structural_defects": {
                "duplicate_review_ids": dup_review_ids,
                "repeated_user_item_pairs": repeated_pairs,
                "conflicting_feedback_pairs": conflicting_pairs,
            },
            "retained_cohort_reviews": len(cohort_rows),
            "policy": (
                f"Retain all {len(cohort_rows)} cohort interactions (including negative, short, blank, "
                "non-English, and repeated/promotional-flagged reviews) in chronological history and "
                "seen-item masks; form graph edges only from unique positive user-item pairs; restrict "
                "opinion-text views using documented English/length/cutoff rules."
            ),
        },
        "opinion_handoff": {
            "id_schema_note": "item_id is a string in all history, target, and opinion candidate exports.",
            "validation": {
                "path": _rel_path(opinion_train_path),
                "sha256": data_files_sha256[opinion_train_path.name],
                "rows": len(opinion_train_rows),
                "unique_users": len({row["user_id"] for row in opinion_train_rows}),
                "cutoff_utc": settings.get("validation_cutoff_utc"),
            },
            "test": {
                "path": _rel_path(opinion_refit_path),
                "sha256": data_files_sha256[opinion_refit_path.name],
                "rows": len(opinion_refit_rows),
                "unique_users": len({row["user_id"] for row in opinion_refit_rows}),
                "cutoff_utc": settings.get("test_cutoff_utc"),
            },
        },
        "human_verification_status": {
            **spotcheck,
            "owner_signoff": "pending",
        },
        "known_limitations": [
            "Public profile dates have day-level precision for most reviews (+38h conservative upper bound).",
            "Profiles without a displayed edit date are assumed unedited by the UI.",
            "Cohort is a conditional active-reviewer sample (>=3 positive in-catalog training games), not representative of all Steam users.",
            "Short (<20 tokens) and blank reviews are excluded from opinion-text extraction only while remaining in graph histories.",
            (
                f"Acquisition provenance: {sampling_audit.get('profiles_attempted')} profiles attempted / "
                f"{http_attempts} HTTP attempts under {policy_note}."
            ),
        ],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evaluation-version", type=str, required=True)
    args = parser.parse_args()

    manifest = register_manifest(args.dataset_dir, args.output, args.evaluation_version)
    print(json.dumps({
        "output": str(args.output),
        "evaluation_version": manifest["evaluation_version"],
        "status": manifest["status"],
        "team_plan_gate": manifest["team_plan_gate"],
        "human_verification_status": manifest["human_verification_status"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
