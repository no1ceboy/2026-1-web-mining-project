"""Independent post-collection consistency, leakage, graph and privacy checks."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import statistics

from steam_crawler import ROOT, atomic_text, read_jsonl, utc_now, write_json
from collection_control import joint_goals_enabled, reserve_budget_enabled, retain_all_train_eligible


def date_epoch(value):
    from datetime import datetime
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def graph_stats(rows):
    edges = {(row["user_id"], row["item_id"]) for row in rows if row["positive_interaction"]}
    user_degree = Counter(user for user, item in edges)
    item_degree = Counter(item for user, item in edges)
    adjacency = defaultdict(set)
    for user, item in edges:
        adjacency[("u", user)].add(("i", item))
        adjacency[("i", item)].add(("u", user))
    remaining = set(adjacency)
    components = []
    while remaining:
        todo = [remaining.pop()]
        nodes = set(todo)
        while todo:
            node = todo.pop()
            for neighbor in adjacency[node]:
                if neighbor not in nodes:
                    nodes.add(neighbor)
                    remaining.discard(neighbor)
                    todo.append(neighbor)
        components.append({"users": sum(kind == "u" for kind, key in nodes),
                           "items": sum(kind == "i" for kind, key in nodes),
                           "edges": sum(len(adjacency[node]) for node in nodes) // 2})
    largest = max(components, key=lambda part: part["users"] + part["items"], default={"users": 0, "items": 0, "edges": 0})
    return {"users": len(user_degree), "items": len(item_degree), "positive_edges": len(edges),
            "positive_user_degree_min": min(user_degree.values(), default=0),
            "positive_user_degree_median": statistics.median(user_degree.values()) if user_degree else 0,
            "positive_user_degree_mean": statistics.mean(user_degree.values()) if user_degree else 0,
            "positive_user_degree_max": max(user_degree.values(), default=0),
            "positive_item_degree_min": min(item_degree.values(), default=0),
            "components": len(components), "largest_component": largest,
            "largest_component_node_share": (largest["users"] + largest["items"]) / len(adjacency) if adjacency else 0,
            "user_degree_distribution": dict(sorted(Counter(user_degree.values()).items()))}


def verify(output, write_reports=False):
    output = Path(output)
    manifest = json.loads((output / "sampling_manifest.json").read_text(encoding="utf-8"))
    split = json.loads((output / "split_manifest.json").read_text(encoding="utf-8"))
    audit = json.loads((output / "sampling_audit.json").read_text(encoding="utf-8"))
    settings = manifest["settings"]
    errors, warnings = [], []

    def check(condition, message):
        if not condition:
            errors.append(message)

    for mapping in ["data_files_sha256", "source_manifests_sha256"]:
        for name, digest in split[mapping].items():
            check((output / name).exists() and hashlib.sha256((output / name).read_bytes()).hexdigest() == digest,
                  f"Hash mismatch: {name}")
    check(hashlib.sha256((output / "discovered_reviews.jsonl").read_bytes()).hexdigest() == manifest["data_sha256"], "Raw discovery/manifest hash mismatch")
    if manifest.get("public_export_version"):
        proof_path = output / "privacy_transform_manifest.json"
        check(proof_path.exists(), "Missing privacy transformation provenance")
        if proof_path.exists():
            proof = json.loads(proof_path.read_text(encoding="utf-8"))
            check(proof["version"] == manifest["public_export_version"], "Privacy export version mismatch")
            check(proof["public_data_sha256"] == manifest["data_sha256"], "Privacy public data hash mismatch")
            check(proof["source_data_sha256"] == manifest["collected_data_sha256"], "Privacy original data hash mismatch")
            check(proof["source_sampling_manifest_sha256"] == manifest["original_sampling_manifest_sha256"], "Privacy original manifest hash mismatch")
            check("privacy_transform_manifest.json" in split["source_manifests_sha256"], "Unbound privacy transformation manifest")
            warnings.append("Public prose contains documented identifier redactions; original source replay requires the encrypted local archive.")
    names = ["discovered_reviews", "cohort_reviews", "train_reviews", "refit_reviews",
             "opinion_train_candidates", "opinion_refit_candidates", "validation_targets", "test_targets"]
    data = {name: read_jsonl(output / (name + ".jsonl")) for name in names}
    for name, rows in data.items():
        check(len({row["review_id"] for row in rows}) == len(rows), f"Duplicate review IDs: {name}")
    raw_ids = {row["review_id"] for row in data["discovered_reviews"]}
    for name in names[1:]:
        check(all(row["review_id"] in raw_ids for row in data[name]), f"Unknown raw IDs: {name}")
    cohort = set(split["cohort_user_ids"])
    if retain_all_train_eligible(manifest):
        check(split.get("collection_completion_policy") == manifest["collection_completion_policy"], "Completion policy differs across manifests")
        expected = {user for user, profile in manifest["profiles"].items() if profile.get("train_eligible") is True}
        check(cohort == expected, "Completion policy omitted train-eligible users from the collected prefix")
        if joint_goals_enabled(manifest):
            warnings.append("User and retained-review minima control batch-level stopping; aggregate history volume influences the final prefix length.")
        elif reserve_budget_enabled(manifest):
            warnings.append("Fixed-budget reserve extension; preserve parent acquisition lineage and obtain a new evaluation-owner decision before replacing the handoff.")
    check(len(cohort) == len(split["cohort_user_ids"]), "Duplicate cohort users")
    check({row["user_id"] for row in data["cohort_reviews"]} == cohort, "Cohort roster differs from review users")
    check(len(data["cohort_reviews"]) == audit["selected_reviews"], "Cohort count differs from audit")
    check(len(data["discovered_reviews"]) == manifest["record_count"], "Raw count differs from manifest")
    pairs = Counter((row["user_id"], row["item_id"]) for row in data["cohort_reviews"])
    check(not any(count > 1 for count in pairs.values()), "Repeated user-item records in cohort need a chronological resolution policy")
    check(all(manifest["profiles"].get(user, {}).get("status") == "complete" for user in cohort), "Incomplete source profile in cohort")
    catalogue = {str(app["app_id"]) for app in manifest["apps"]}
    check(all(row["item_id"] in catalogue for row in data["cohort_reviews"]), "Item outside frozen catalogue")
    check(all(app["metadata_status"] in {"verified_live", "verified_existing_audit"} for app in manifest["apps"]), "Unverified catalogue metadata")
    start = date_epoch(settings["observation_start_utc"])
    validation_cutoff = date_epoch(settings["validation_cutoff_utc"])
    test_cutoff = date_epoch(settings["test_cutoff_utc"])
    end = date_epoch(settings["observation_end_utc"])

    def upper(row):
        return row["timestamp"] if row["timestamp_precision"] == "second" else row["timestamp"] + settings["community_date_upper_bound_hours"] * 3600

    minimum_history = settings["minimum_positive_training_games"]
    train_positive = defaultdict(set)
    for row in data["train_reviews"]:
        if row["positive_interaction"]:
            train_positive[row["user_id"]].add(row["item_id"])
    check(all(len(train_positive[user]) >= minimum_history for user in cohort), "Cohort history rule fails using training rows alone")
    for phase, cutoff in [("train", validation_cutoff), ("refit", test_cutoff)]:
        for row in data[phase + "_reviews"]:
            check(row["user_id"] in cohort, f"Non-cohort user in {phase}")
            check(row["event_time_lower_utc"] >= start and upper(row) < cutoff and row["available_after_utc"] < cutoff,
                  f"Future interaction in {phase}: {row['review_id']}")
            text_time = row.get("text_available_after_utc", row["available_after_utc"])
            check(text_time < cutoff or (row["text"] == "" and row["title"] == ""), f"Unavailable text exposed in {phase}: {row['review_id']}")
        opinions = data["opinion_" + phase + "_candidates"]
        for row in opinions:
            check(row.get("text_available_after_utc", row["available_after_utc"]) < cutoff,
                  f"Future opinion text in {phase}: {row['review_id']}")
            check(row["language"] == "english" and len(row["text"].split()) >= settings["minimum_opinion_tokens"],
                  f"Opinion flag mismatch in {phase}: {row['review_id']}")
    for phase, history_name, cutoff, window_end, mask_name in [
        ("validation", "train_reviews", validation_cutoff, test_cutoff, "seen_items_before_validation"),
        ("test", "refit_reviews", test_cutoff, end, "seen_items_before_test")]:
        history = data[history_name]
        history_ids = {row["review_id"] for row in history}
        positive_items = {row["item_id"] for row in history if row["positive_interaction"]}
        positive_users = {row["user_id"] for row in history if row["positive_interaction"]}
        masks = {row["user_id"]: set(row["item_ids"]) for row in read_jsonl(output / (mask_name + ".jsonl"))}
        raw_by_id = {row["review_id"]: row for row in data["cohort_reviews"]}
        targets = data[phase + "_targets"]
        check(len({row["user_id"] for row in targets}) == len(targets), f"Multiple targets/user in {phase}")
        for target in targets:
            source = raw_by_id.get(target["review_id"])
            check(source is not None, f"Missing target source in {phase}")
            if source is None:
                continue
            check(target["review_id"] not in history_ids, f"Target leaked into history in {phase}")
            check(source["positive_interaction"] is True and source["event_time_lower_utc"] >= cutoff and upper(source) < window_end,
                  f"Invalid target label/window in {phase}")
            check(source["timestamp_updated"] == source["timestamp"] and source["available_after_utc"] < window_end,
                  f"Edited/unavailable target in {phase}")
            check(target["user_id"] in positive_users and target["item_id"] in positive_items, f"Cold target in {phase}")
            check(target["item_id"] not in masks.get(target["user_id"], set()), f"Previously reviewed target in {phase}")
            check(target["candidate_count"] == len(positive_items - masks.get(target["user_id"], set())), f"Candidate mismatch in {phase}")
        check(len(targets) == audit[phase]["eligible_target_users"], f"Target count differs from audit: {phase}")
    privacy = []
    for path in output.iterdir():
        if path.is_file() and path.suffix in {".json", ".jsonl", ".csv", ".md"}:
            content = path.read_text(encoding="utf-8")
            if re.search(r'(?<![a-fA-F0-9])765611[0-9]{11}(?![a-fA-F0-9])', content) or re.search(r'steamcommunity\.com/(?:profiles/[0-9]{17}|id/[^\s"<>]+)', content):
                privacy.append(path.name)
    check(not privacy, "Potential raw SteamIDs/profile URLs in public outputs: " + ", ".join(privacy))
    if not audit["planning_gate_passed"]:
        warnings.append("The registered sample-size/coverage planning gate is not met; valid data alone does not establish final model-quality feasibility.")
    warnings += ["Human source spot checks and aspect/sentiment validation remain separate from automated integrity checks.",
                 "Public day-level dates and inferred missing edit dates retain the documented source uncertainty."]
    train_graph = graph_stats(data["train_reviews"])
    refit_graph = graph_stats(data["refit_reviews"])
    opinion_users = {row["user_id"] for row in data["opinion_train_candidates"]}
    opinion_items = {row["item_id"] for row in data["opinion_train_candidates"]}
    summary = {"verified_at_utc": utc_now(), "dataset_version": settings["dataset_version"],
               "integrity_passed": not errors, "errors": sorted(set(errors)), "warnings": warnings,
               "planning_gate_passed": audit["planning_gate_passed"],
               "counts": {name: len(rows) for name, rows in data.items()},
               "cohort_users": len(cohort), "train_graph": train_graph, "refit_graph": refit_graph,
               "opinion_train_users": len(opinion_users), "opinion_train_items": len(opinion_items),
               "opinion_train_user_coverage": len(opinion_users) / len(cohort) if cohort else 0,
               "privacy_scan_flagged_files": privacy}
    if write_reports:
        write_json(output / "verification_report.json", summary)
    lines = ["# Post-collection verification", "", f"Verified: {summary['verified_at_utc']}.",
             f"Automated integrity: **{'PASS' if not errors else 'FAIL'}**. Planning gate: **{audit['planning_gate_passed']}**.", "",
             f"Cohort: {len(cohort)} users / {len(data['cohort_reviews'])} reviews.",
             f"Train positive edges: {train_graph['positive_edges']}; games: {train_graph['items']}; median positive history: {train_graph['positive_user_degree_median']}.",
             f"Train graph components: {train_graph['components']}; largest node share: {train_graph['largest_component_node_share']:.2%}.",
             f"Validation/test target users: {len(data['validation_targets'])}/{len(data['test_targets'])}.",
             f"Opinion-training text user coverage: {len(opinion_users)}/{len(cohort)} ({summary['opinion_train_user_coverage']:.2%}).", "",
             "Checks cover hashes, IDs, user-item duplicates, historical availability, masked text, cohort training histories, held-out target exclusion, candidate sets, metadata and published identifier patterns.", ""]
    lines.extend("- ERROR: " + message for message in summary["errors"])
    lines.extend("- NOTE: " + message for message in warnings)
    if write_reports:
        atomic_text(output / "verification_report.md", "\n".join(lines) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--write-reports", action="store_true", help="Write reports only in an unpublished staging directory; default verification is read-only")
    args = parser.parse_args()
    result = verify(args.output_dir, args.write_reports)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["integrity_passed"] else 1)
