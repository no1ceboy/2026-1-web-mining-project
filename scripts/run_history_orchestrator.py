"""Resume verified whole-history batches until both user and review minima hold.

Source limits/deadline and human/evaluation approval remain independent. A single
controller lease prevents competing supervisors. Status is durable and snapshots
are immutable. The controller never commits/pushes or fills human labels.
"""

import argparse
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import time

from collection_control import JOINT_GOALS, assert_collection_allowed, joint_goals_enabled, keep_system_awake, target_progress
from export_history_spotcheck import export
from publish_history_snapshot import publish
from steam_crawler import read_jsonl, utc_now, write_json
from steam_history_sampler import epoch, load_settings, output_lock, run
from verify_history_dataset import verify


def read_object(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def snapshot_path(root, manifest, attempts):
    fingerprint = hashlib.sha256(json.dumps(manifest, sort_keys=True).encode()).hexdigest()[:12]
    return root / f"profiles_{len(manifest['profiles']):05d}_requests_{attempts:05d}_joint_v1_{fingerprint}"


def checked_snapshot(source, destination):
    if not destination.exists():
        publish(source, destination)
    metadata = read_object(destination / "snapshot_manifest.json")
    for name, expected in metadata["files_sha256"].items():
        if hashlib.sha256((destination / name).read_bytes()).hexdigest() != expected:
            raise ValueError("Frozen snapshot hash mismatch: " + name)
    if not verify(destination)["integrity_passed"]:
        raise ValueError("Snapshot failed independent integrity checks")
    if not (destination / "source_spotcheck_template.csv").exists():
        export(destination)
    return read_object(destination / "sampling_audit.json")


def limit_reason(manifest, attempts, stop_at):
    if time.time() >= epoch(stop_at) or manifest["status"] == "paused_collection_deadline":
        return "deadline_reached"
    if attempts >= manifest["settings"]["max_http_attempts"]:
        return "request_limit_reached"
    if len(manifest["profiles"]) >= manifest["settings"]["max_profile_users"] and not any(
            profile.get("status") == "in_progress" for profile in manifest["profiles"].values()):
        return "profile_limit_reached"
    if manifest["status"] == "profile_frame_exhausted_or_user_cap":
        return "candidate_frame_exhausted"
    return None


def run_controller(config, output, snapshots, stop_at, batch_size=100, prevent_idle_sleep=True):
    output, snapshots = Path(output).resolve(), Path(snapshots).resolve()
    assert_collection_allowed(output)
    if not 1 <= batch_size <= 100:
        raise ValueError("Batch size must be between 1 and 100")
    settings, _, _ = load_settings(config)
    snapshots.mkdir(parents=True, exist_ok=True)
    state_path = output / "orchestration_state.json"
    with output_lock(output / ".orchestrator"):
        previous = read_object(state_path) if state_path.exists() else {}
        state = {**previous, "controller_version": "joint-orchestrator-v1", "policy": JOINT_GOALS,
                 "pid": os.getpid(), "started_at_utc": previous.get("started_at_utc", utc_now()),
                 "last_started_at_utc": utc_now(), "minimum_users": settings["target_cohort_users"],
                 "minimum_retained_reviews": settings["target_cohort_reviews"], "stop_at_utc": stop_at,
                 "batch_size": batch_size, "network_resumes_used": previous.get("network_resumes_used", 0),
                 "source_spotcheck_status": "pending_human_review", "split_approval_status": "requires_evaluation_owner_review"}

        def status(value, **fields):
            state.update(status=value, updated_at_utc=utc_now(), **fields)
            write_json(state_path, state)

        resume_network = False
        evaluated_this_run = None
        try:
            with keep_system_awake() if prevent_idle_sleep else nullcontext(False):
                status("starting", prevents_idle_sleep=prevent_idle_sleep and os.name == "nt")
                while True:
                    try:
                        with output_lock(output):
                            manifest_file = output / "sampling_manifest.json"
                            manifest = read_object(manifest_file) if manifest_file.exists() else None
                            if manifest:
                                if manifest["settings"] != settings:
                                    raise ValueError("Source configuration changed; a new collection version is required")
                                if manifest.get("collection_stop_at_utc"):
                                    stop_at = min([stop_at, manifest["collection_stop_at_utc"]], key=epoch)
                                    state["stop_at_utc"] = stop_at
                                if not joint_goals_enabled(manifest):
                                    # A local, no-network checkpoint registers the explicit
                                    # protocol revision without changing observation bytes.
                                    run(config, output, 0, stop_at, joint_goals=True)
                                    manifest = read_object(manifest_file)
                            requests = read_jsonl(output / "sampling_requests.jsonl")
                            destination = snapshot_path(snapshots, manifest, len(requests)) if manifest else None
                            needs_collection = (not manifest or not manifest["profiles"]
                                                or manifest["status"] == "collecting_histories"
                                                or evaluated_this_run == destination.name)
                            if needs_collection:
                                reason = limit_reason(manifest, len(requests), stop_at) if manifest else ("deadline_reached" if time.time() >= epoch(stop_at) else None)
                                if reason:
                                    status(reason)
                                    return state
                                if (output / "orchestrator_stop.request").exists():
                                    status("stopped_by_request")
                                    return state
                                if manifest and manifest["status"] == "paused_source_or_request_budget" and not resume_network:
                                    status("source_unavailable")
                                    return state
                                resume_network = False
                                status("collecting_batch")
                                run(config, output, batch_size, stop_at, joint_goals=True)
                                manifest = read_object(manifest_file)
                                requests = read_jsonl(output / "sampling_requests.jsonl")
                                destination = snapshot_path(snapshots, manifest, len(requests))
                            if not manifest["profiles"]:
                                status(limit_reason(manifest, len(requests), stop_at) or "source_unavailable_before_history_collection")
                                return state
                    except RuntimeError as exc:
                        if str(exc) != "Another collector owns this output directory":
                            raise
                        if time.time() >= epoch(stop_at):
                            status("deadline_reached_waiting_for_writer")
                            return state
                        status("waiting_for_source_writer")
                        time.sleep(5)
                        continue

                    status("verifying_snapshot", pending_snapshot=str(destination))
                    audit = checked_snapshot(output, destination)
                    targets = target_progress(audit, settings)
                    evaluated_this_run = destination.name
                    status("batch_verified", latest_snapshot=str(destination), **targets,
                           evaluated_source_fingerprint=destination.name,
                           planning_gate_passed=audit["planning_gate_passed"], profiles=len(manifest["profiles"]),
                           raw_reviews=manifest["record_count"], http_attempts=len(requests))
                    write_json(output / "collection_progress.json", {
                        "updated_at_utc": utc_now(), "latest_snapshot": str(destination),
                        "collection_status": manifest["status"], "controller_status": "batch_verified",
                        "completion_policy": JOINT_GOALS, "stop_at_utc": stop_at,
                        "profiles": len(manifest["profiles"]), "raw_reviews": manifest["record_count"],
                        "cohort_users": audit["selected_users"], "cohort_reviews": audit["selected_reviews"],
                        "validation_users": audit["validation"]["eligible_target_users"],
                        "test_users": audit["test"]["eligible_target_users"],
                        "planning_gate_passed": audit["planning_gate_passed"], **targets,
                        "source_spotcheck_status": "pending_human_review", "split_approval_status": "requires_evaluation_owner_review"})
                    print(json.dumps({"snapshot": destination.name, **targets}), flush=True)
                    if targets["both_targets_met"]:
                        status("completed", completion_evidence="Integrity-verified immutable whole-history snapshot")
                        write_json(output / "collection_complete.json", state)
                        return state
                    reason = limit_reason(manifest, len(requests), stop_at)
                    if reason:
                        status(reason)
                        return state
                    if manifest["status"] == "paused_source_or_request_budget":
                        last = requests[-1] if requests else {}
                        if (state["network_resumes_used"] < 2 and last.get("http_status") is None
                                and last.get("outcome") == "failure"
                                and last.get("error_type") in {"URLError", "TimeoutError", "OSError", "ConnectionResetError"}):
                            state["network_resumes_used"] += 1
                            status("network_cooldown")
                            time.sleep(30)
                            resume_network = True
                        else:
                            status("source_unavailable")
                            return state
                    elif manifest["status"] not in {"paused_profile_budget", "training_cohort_target_reached", "interrupted", "collecting_histories"}:
                        status("source_stopped", source_status=manifest["status"])
                        return state
        except KeyboardInterrupt:
            status("interrupted")
            raise
        except Exception as exc:
            status("failed", exception_type=type(exc).__name__, error_log="Private controller stderr; source and prior snapshots retained")
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--snapshot-root", type=Path, required=True)
    parser.add_argument("--stop-at-utc", required=True)
    parser.add_argument("--batch-size", type=int, default=100)
    parser.add_argument("--allow-idle-sleep", action="store_true")
    args = parser.parse_args()
    result = run_controller(args.config, args.output_dir, args.snapshot_root, args.stop_at_utc,
                            args.batch_size, not args.allow_idle_sleep)
    print(json.dumps({"status": result["status"], "users": result.get("users"),
                      "retained_reviews": result.get("retained_reviews")}), flush=True)
    raise SystemExit(0 if result["status"] == "completed" else 1)
