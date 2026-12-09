"""Collect a fixed-budget backup extension without changing the frozen handoff.

Prepare locally without HTTP, push the branch, then run bounded verified batches.
Only published, privacy-safe snapshots may later be submitted; live state is ignored.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import time

from collection_control import RESERVE_BUDGET, keep_system_awake
from export_history_spotcheck import export
from publish_history_snapshot import publish
from steam_crawler import ROOT, fingerprint, read_jsonl, utc_now, write_json
from steam_history_sampler import checkpoint, dpapi, epoch, load_settings, output_lock, run, save_private


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def prepare(config, parent, output):
    config, parent, output = Path(config), Path(parent).resolve(), Path(output).resolve()
    if output.exists() or output == parent or output.is_relative_to(parent):
        raise FileExistsError("Prepare a new reserve directory; preserve the parent and existing reserves")
    settings, _, apps = load_settings(config)
    private = Path(os.environ["LOCALAPPDATA"]) / "WebMining/private_sampling"
    signature = fingerprint({"settings": settings, "apps": apps})
    private_path = private / (signature + ".dpapi")
    if private_path.exists():
        raise FileExistsError("Reserve private state already exists; resume its registered output")
    with output_lock(parent):
        source = read(parent / "sampling_manifest.json")
        records = read_jsonl(parent / "discovered_reviews.jsonl")
        raw = (parent / "discovered_reviews.jsonl").read_bytes()
        if hashlib.sha256(raw).hexdigest() != source["data_sha256"]:
            raise ValueError("Parent source hash mismatch")
        allowed_changes = {"dataset_version", "max_profile_users", "max_http_attempts", "protocol_note",
                           "target_cohort_users", "target_cohort_reviews", "minimum_cohort_users_for_evaluation",
                           "minimum_validation_users", "minimum_test_users"}
        if any(settings.get(key) != value for key, value in source["settings"].items() if key not in allowed_changes):
            raise ValueError("Reserve changes catalogue, dates, priority or another protected sampling rule")
        base_profiles, base_requests = len(source["profiles"]), len(read_jsonl(parent / "sampling_requests.jsonl"))
        additional_profiles = settings["max_profile_users"] - base_profiles
        additional_requests = settings["max_http_attempts"] - base_requests
        if not 1 <= additional_profiles <= 500 or not 1 <= additional_requests <= 1500:
            raise ValueError("Reserve exceeds its registered additional budget")
        private_source = read_private(private / (source["config_sha256"] + ".dpapi"))
        if private_source["output_directory_sha256"] != hashlib.sha256(str(parent).encode()).hexdigest():
            raise ValueError("Parent private state belongs to a different output")
        handoff = ROOT / "outputs/steam_history_team_handoff_20261209"
        parent_snapshot_sha = hashlib.sha256((handoff / "snapshot_manifest.json").read_bytes()).hexdigest()
        policy = {"version": RESERVE_BUDGET, "registered_at_utc": utc_now(),
                  "base_profiles": base_profiles, "base_http_attempts": base_requests,
                  "base_source_rows": len(records), "base_source_sha256": source["data_sha256"],
                  "parent_snapshot_sha256": parent_snapshot_sha,
                  "parent_collection_policy": source.get("collection_completion_policy"),
                  "additional_profile_limit": additional_profiles, "additional_request_limit": additional_requests,
                  "stop_at_utc": "2026-12-10T11:00:00Z",
                  "stopping_rule": "Fixed additional profiles/HTTP attempts, source failure or deadline; no target/text/metric yield stopping.",
                  "purpose": "Backup extension requested after branch submission; not an approved replacement benchmark."}
        state = {**source, "seeds": private_source["seeds"], "settings": settings,
                 "dataset_version": settings["dataset_version"], "config_sha256": signature,
                 "output_directory_sha256": hashlib.sha256(str(output).encode()).hexdigest(),
                 "collection_completion_policy": policy, "status": "paused_profile_budget",
                 "started_at_utc": utc_now(), "collection_stop_at_utc": policy["stop_at_utc"]}
        state.pop("last_error", None)
        output.mkdir(parents=True)
        for name in ["seed_manifest.json", "sampling_requests.jsonl", "community_robots.txt"]:
            shutil.copyfile(parent / name, output / name)
        save_private(private_path, state)
        checkpoint(output, private_path, state, records, settings)
        if (output / "discovered_reviews.jsonl").read_bytes() != raw:
            raise ValueError("Reserve preparation changed source bytes")
        write_json(output / "collection_scope.json", {"expanded_collection_authorized": True,
                   "status": "prepared_no_requests_issued", **policy})
    return policy


def read_private(path):
    return json.loads(dpapi(Path(path).read_bytes(), decrypt=True))


def collect(config, output, snapshots, batch_size):
    output, snapshots = Path(output).resolve(), Path(snapshots).resolve()
    with output_lock(output / ".reserve_controller"), keep_system_awake():
        scope = read(output / "collection_scope.json")
        if scope.get("version") != RESERVE_BUDGET or scope.get("expanded_collection_authorized") is not True:
            raise ValueError("Missing reserve authorization")
        progress = output / "reserve_progress.json"
        current = read(progress) if progress.exists() else {}
        def status(value, **fields):
            current.update(updated_at_utc=utc_now(), status=value, stop_at_utc=scope["stop_at_utc"], **fields)
            write_json(progress, current)
        status("starting")
        try:
            while True:
                manifest = read(output / "sampling_manifest.json")
                attempts = len(read_jsonl(output / "sampling_requests.jsonl"))
                profiles = len(manifest["profiles"])
                fields = {"profiles": profiles, "http_attempts": attempts,
                          "additional_profiles": profiles - scope["base_profiles"],
                          "additional_http_attempts": attempts - scope["base_http_attempts"]}
                reason = ("deadline_reached" if time.time() >= epoch(scope["stop_at_utc"]) else
                          "profile_budget_reached" if profiles >= manifest["settings"]["max_profile_users"] else
                          "request_budget_reached" if attempts >= manifest["settings"]["max_http_attempts"] else
                          "stopped_by_request" if (output / "reserve_stop.request").exists() else None)
                if reason:
                    status(reason, **fields)
                    return
                if manifest["status"] not in {"paused_profile_budget", "collecting_histories", "interrupted"}:
                    status("source_stopped", source_status=manifest["status"], **fields)
                    return
                status("collecting_batch", **fields)
                with output_lock(output):
                    run(config, output, min(batch_size, manifest["settings"]["max_profile_users"] - profiles), scope["stop_at_utc"])
                    # run() returns private runtime state. checkpoint() refreshes
                    # record_count/data_sha256 in the public manifest on disk.
                    manifest = read(output / "sampling_manifest.json")
                attempts = len(read_jsonl(output / "sampling_requests.jsonl"))
                raw = (output / "discovered_reviews.jsonl").read_bytes()
                prefix = b"".join(raw.splitlines(keepends=True)[:scope["base_source_rows"]])
                if hashlib.sha256(prefix).hexdigest() != scope["base_source_sha256"]:
                    raise ValueError("Reserve altered its inherited source prefix")
                destination = snapshots / f"profiles_{len(manifest['profiles']):05d}_requests_{attempts:05d}"
                status("verifying_batch", profiles=len(manifest["profiles"]), http_attempts=attempts)
                publish(output, destination)
                export(destination)
                audit = read(destination / "sampling_audit.json")
                fields = {"profiles": len(manifest["profiles"]), "http_attempts": attempts,
                          "additional_profiles": len(manifest["profiles"]) - scope["base_profiles"],
                          "additional_http_attempts": attempts - scope["base_http_attempts"],
                          "additional_source_rows": manifest["record_count"] - scope["base_source_rows"],
                          "cohort_users": audit["selected_users"], "cohort_reviews": audit["selected_reviews"],
                          "latest_verified_snapshot": str(destination), "integrity_passed": True,
                          "source_status": manifest["status"]}
                status("batch_verified", **fields)
                print(json.dumps(fields), flush=True)
                if len(manifest["profiles"]) >= manifest["settings"]["max_profile_users"]:
                    status("profile_budget_reached", **fields)
                    return
                if manifest["status"] not in {"paused_profile_budget", "collecting_histories"}:
                    status("source_stopped", **fields)
                    return
        except BaseException as exc:
            status("interrupted" if isinstance(exc, KeyboardInterrupt) else "failed", error_type=type(exc).__name__)
            raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--parent-output", type=Path, default=ROOT / "outputs/steam_history_full_v2")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs/steam_history_reserve_v1")
    parser.add_argument("--snapshot-root", type=Path, default=Path(os.environ["LOCALAPPDATA"]) / "WebMining/history_snapshots/steam_history_reserve_v1")
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--batch-size", type=int, default=100)
    args = parser.parse_args()
    if not 1 <= args.batch_size <= 100:
        parser.error("Batch size must be 1..100")
    if args.prepare_only:
        print(json.dumps(prepare(args.config, args.parent_output, args.output_dir), indent=2))
    else:
        collect(args.config, args.output_dir, args.snapshot_root, args.batch_size)
