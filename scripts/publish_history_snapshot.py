"""Copy a stopped collection checkpoint, build/check it, publish a new snapshot.

The live collector directory is never an input for downstream model runs. The
exclusive collector lock protects the copy. An existing snapshot is never edited.
"""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile

from audit_history_quality import build_audit, render_markdown
from build_history_dataset import build
from public_privacy_export import prepare_public_copy
from steam_crawler import ROOT, atomic_text, utc_now, write_json
from steam_history_sampler import output_lock
from verify_history_dataset import verify

sys.path.insert(0, str(ROOT / "src"))
from webmining.evaluation import load_ranking_split


def publish(source, destination):
    source, destination = Path(source).resolve(), Path(destination).resolve()
    if source == destination or destination.exists():
        raise FileExistsError("Publish to a new snapshot directory; source/existing snapshots cannot be overwritten")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".snapshot-", dir=destination.parent) as temporary:
        staged = Path(temporary) / "data"
        staged.mkdir()
        with output_lock(source):
            for name in ["discovered_reviews.jsonl", "sampling_manifest.json", "seed_manifest.json", "sampling_requests.jsonl", "community_robots.txt"]:
                shutil.copyfile(source / name, staged / name)
        privacy = prepare_public_copy(staged)
        stats = build(staged)
        report = verify(staged, write_reports=True)
        if not report["integrity_passed"]:
            raise ValueError("Snapshot rejected by independent checks: " + "; ".join(report["errors"]))
        audit = build_audit(staged)
        write_json(staged / "text_quality_audit.json", audit)
        atomic_text(staged / "text_quality_audit.md", render_markdown(audit))
        loader = {}
        for phase in ("validation", "test"):
            split = load_ranking_split(staged, phase)
            loader[phase] = {"target_users": len(split.targets), "positive_edges": len(split.positive_edges),
                             "warm_items": len(split.warm_items)}
        code_paths = sorted((ROOT / "scripts").glob("*.py"))
        code_paths += [ROOT / "requirements-sampling.txt"]
        write_json(staged / "snapshot_manifest.json", {
            "snapshot_id": destination.name, "frozen_at_utc": utc_now(),
            "source_directory": source.relative_to(ROOT).as_posix(),
            "dataset_version": stats["dataset_version"], "collection_status": stats["collection_status"],
            "public_export_version": privacy["version"] if privacy else "unmodified-source-v1",
            "collection_completion_policy": stats.get("collection_completion_policy"),
            "profiles_attempted": stats["profiles_attempted"], "selected_users": stats["selected_users"],
            "source_code_base_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
            "source_code_sha256": {path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in code_paths},
            "runtime": {"python": platform.python_version(), "platform": platform.platform()},
            "shared_loader_check": loader,
            "source_spotcheck_status": "pending_human_review",
            "split_approval_status": "requires_evaluation_owner_review",
            "files_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in staged.iterdir() if path.is_file()}})
        staged.rename(destination)
    print(json.dumps({"snapshot": str(destination), "profiles": stats["profiles_attempted"],
                      "users": stats["selected_users"], "reviews": stats["selected_reviews"],
                      "validation": stats["validation"]["eligible_target_users"], "test": stats["test"]["eligible_target_users"],
                      "integrity_passed": report["integrity_passed"], "planning_gate_passed": stats["planning_gate_passed"]}, indent=2))
    return destination


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    publish(args.source, args.destination)
