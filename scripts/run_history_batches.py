"""Continue bounded batches, verifying immutable local snapshots after each.

Waits for an existing collector's lock, then continues its saved checkpoint.
Stops on source failure, integrity failure, registered ceilings, or deadline.
This local runner does not approve a split, fill human labels, commit, or push.
"""

import argparse
import json
from pathlib import Path
import time

from export_history_spotcheck import export
from publish_history_snapshot import publish
from steam_crawler import read_jsonl, utc_now, write_json
from steam_history_sampler import epoch, output_lock, run


def continue_batches(config, output, snapshots, stop_at, batch_size=100):
    output, snapshots = Path(output), Path(snapshots)
    snapshots.mkdir(parents=True, exist_ok=True)
    network_resumes_used = 0
    resume_network_failure = False
    while True:
        if time.time() >= epoch(stop_at):
            print("Collection deadline reached.", flush=True)
            return
        try:
            with output_lock(output):
                manifest_path = output / "sampling_manifest.json"
                manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else None
                count = len(manifest.get("profiles", {})) if manifest else 0
                requests = read_jsonl(output / "sampling_requests.jsonl")
                destination = snapshots / f"profiles_{count:05d}_requests_{len(requests):05d}"
                # First publish the stopped batch that the previous process made.
                if not manifest or not (count and not destination.exists()):
                    if manifest and not resume_network_failure and manifest["status"] not in {"paused_profile_budget", "interrupted", "discovering_seeds", "collecting_histories"}:
                        print("Stopped: " + manifest["status"], flush=True)
                        return
                    resume_network_failure = False
                    run(config, output, batch_size, stop_at)
                    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
                    count = len(manifest["profiles"])
                    requests = read_jsonl(output / "sampling_requests.jsonl")
                    destination = snapshots / f"profiles_{count:05d}_requests_{len(requests):05d}"
        except RuntimeError as exc:
            if str(exc) != "Another collector owns this output directory":
                raise
            time.sleep(5)
            continue
        if destination.exists():
            print("Stopped without additional requests: " + manifest["status"], flush=True)
            return
        publish(output, destination)
        export(destination)
        audit = json.loads((destination / "sampling_audit.json").read_text(encoding="utf-8"))
        write_json(output / "collection_progress.json", {
            "updated_at_utc": utc_now(), "latest_snapshot": str(destination.resolve()),
            "collection_status": manifest["status"], "stop_at_utc": stop_at,
            "profiles": count, "raw_reviews": manifest["record_count"],
            "network_resumes_used": network_resumes_used,
            "cohort_users": audit["selected_users"], "cohort_reviews": audit["selected_reviews"],
            "validation_users": audit["validation"]["eligible_target_users"],
            "test_users": audit["test"]["eligible_target_users"],
            "planning_gate_passed": audit["planning_gate_passed"],
            "source_spotcheck_status": "pending_human_review", "split_approval_status": "requires_evaluation_owner_review"})
        last_request = requests[-1] if requests else {}
        if (manifest["status"] == "paused_source_or_request_budget" and network_resumes_used < 2
                and len(requests) < manifest["settings"]["max_http_attempts"]
                and last_request.get("http_status") is None and last_request.get("outcome") == "failure"
                and last_request.get("error_type") in {"URLError", "TimeoutError", "OSError", "ConnectionResetError"}):
            network_resumes_used += 1
            resume_network_failure = True
            print(f"Network failure; cooldown 30 seconds, bounded resume {network_resumes_used}/2.", flush=True)
            time.sleep(30)
            continue
        if manifest["status"] != "paused_profile_budget":
            print("Stopped: " + manifest["status"], flush=True)
            return


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--snapshot-root", type=Path, required=True)
    parser.add_argument("--stop-at-utc", required=True)
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 100:
        parser.error("batch-size must be between 1 and 100")
    continue_batches(args.config, args.output_dir, args.snapshot_root, args.stop_at_utc, args.batch_size)
