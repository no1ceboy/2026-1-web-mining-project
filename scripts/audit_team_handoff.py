"""Independent, read-only semantic checks and size diagnostics for the handoff.

Outputs are written separately from the immutable dataset. No models are trained,
test scores inspected, source records excluded or human approvals manufactured.
"""

import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
import re

from steam_crawler import ROOT, atomic_text, read_jsonl, utc_now, write_json
from verify_history_dataset import verify


def epoch(value):
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp())


def audit(dataset, output):
    dataset, output = Path(dataset).resolve(), Path(output).resolve()
    if output.is_relative_to(dataset):
        raise ValueError("Audit outputs must be outside the immutable dataset")
    output.mkdir(parents=True, exist_ok=True)
    load = lambda name: json.loads((dataset / name).read_text(encoding="utf-8"))
    manifest, split, snapshot = [load(name) for name in ["sampling_manifest.json", "split_manifest.json", "snapshot_manifest.json"]]
    settings = manifest["settings"]
    start, val, test, end = [epoch(settings[key]) for key in ["observation_start_utc", "validation_cutoff_utc", "test_cutoff_utc", "observation_end_utc"]]
    upper = lambda row: row["timestamp"] + (38 * 3600 if row["timestamp_precision"] == "day" else 0)
    rows = {name: read_jsonl(dataset / (name + ".jsonl")) for name in [
        "discovered_reviews", "cohort_reviews", "train_reviews", "refit_reviews",
        "opinion_train_candidates", "opinion_refit_candidates", "review_quality", "validation_targets", "test_targets"]}
    raw = {row["review_id"]: row for row in rows["discovered_reviews"]}
    cohort = set(split["cohort_user_ids"])
    raw_selected = [row for row in raw.values() if row["user_id"] in cohort]
    errors, checks = [], {}

    def check(name, condition):
        checks[name] = bool(condition)
        if not condition:
            errors.append(name)

    basic = verify(dataset)
    check("existing_integrity_verifier", basic["integrity_passed"])
    check("all_frozen_file_hashes", all(hashlib.sha256((dataset / name).read_bytes()).hexdigest() == value for name, value in snapshot["files_sha256"].items()))
    check("raw_identifier_types", all(isinstance(r["review_id"], str) and r["review_id"].isdigit() and re.fullmatch(r"[a-f0-9]{64}", r["user_id"]) and isinstance(r["item_id"], str) for r in raw.values()))
    check("raw_feedback_types", all(type(r["positive_interaction"]) is bool and r["source_feedback"] is r["positive_interaction"] for r in raw.values()))
    check("raw_time_bounds", all(r["timestamp_updated"] >= r["timestamp"] and r["available_after_utc"] >= max(upper(r), r["timestamp_updated"]) and r["event_time_lower_utc"] == r["timestamp"] - (14 * 3600 if r["timestamp_precision"] == "day" else 0) for r in raw.values()))
    check("cohort_view_exact_ids", {r["review_id"] for r in rows["cohort_reviews"]} == {r["review_id"] for r in raw_selected if r["event_time_lower_utc"] >= start and r["available_after_utc"] < end})
    check("cohort_source_field_fidelity", all(all(value == raw[r["review_id"]].get(key) for key, value in r.items() if key != "language") for r in rows["cohort_reviews"]))
    seeds = {r["user_id"]: r for r in load("seed_manifest.json")["seeds"]}
    by_user = defaultdict(list)
    for r in raw.values():
        by_user[r["user_id"]].append(r)
    eligible = set()
    for user, profile in manifest["profiles"].items():
        history = [r for r in by_user[user] if r["event_time_lower_utc"] >= start and upper(r) < val and r["available_after_utc"] < val]
        if (profile["status"] == "complete" and len({r["item_id"] for r in history if r["positive_interaction"]}) >= 3
                and any(r["review_id"] == seeds[user]["seed_review_id"] and r["positive_interaction"] and r["available_after_utc"] < val for r in by_user[user])):
            eligible.add(user)
    check("cohort_reconstructed_from_train_and_source_only", eligible == cohort)
    quality = {r["review_id"]: r for r in rows["review_quality"]}
    check("quality_flags_match_actual_text", all(quality[r["review_id"]]["tokens"] == len(r["text"].split()) and quality[r["review_id"]]["blank"] == (not r["text"].strip()) and quality[r["review_id"]]["short"] == (len(r["text"].split()) < 20) and quality[r["review_id"]]["detected_language"] == r["language"] for r in rows["cohort_reviews"]))
    phases = {}
    for phase, history_key, opinion_key, cutoff, window_end, mask_name in [
        ("validation", "train_reviews", "opinion_train_candidates", val, test, "seen_items_before_validation"),
        ("test", "refit_reviews", "opinion_refit_candidates", test, end, "seen_items_before_test")]:
        expected_history = [r for r in raw_selected if r["event_time_lower_utc"] >= start and upper(r) < cutoff and r["available_after_utc"] < cutoff]
        check(phase + "_history_exact_ids", {r["review_id"] for r in expected_history} == {r["review_id"] for r in rows[history_key]})
        fidelity = True
        for r in rows[history_key]:
            source = raw[r["review_id"]]
            text_allowed = source.get("text_available_after_utc", source["available_after_utc"]) < cutoff
            for key, value in r.items():
                if key in {"language", "text_available_for_cutoff"}:
                    continue
                expected = "" if key in {"text", "title"} and not text_allowed else source.get(key)
                fidelity = fidelity and value == expected
            fidelity = fidelity and r["text_available_for_cutoff"] is text_allowed
        check(phase + "_source_fidelity_and_text_mask", fidelity)
        masks = {user: set() for user in cohort}
        for r in raw_selected:
            if upper(r) < cutoff:
                masks[r["user_id"]].add(r["item_id"])
        observed_masks = {r["user_id"]: set(r["item_ids"]) for r in read_jsonl(dataset / (mask_name + ".jsonl"))}
        check(phase + "_seen_masks_include_all_prior_negative_and_prestudy_items", masks == observed_masks)
        warm_items = {r["item_id"] for r in expected_history if r["positive_interaction"]}
        expected_targets = {}
        for r in sorted(raw_selected, key=lambda r: (r["timestamp"], r["review_id"])):
            user, item = r["user_id"], r["item_id"]
            if (r["positive_interaction"] and r["event_time_lower_utc"] >= cutoff and upper(r) < window_end
                    and r["available_after_utc"] < window_end and r["timestamp_updated"] == r["timestamp"]
                    and item in warm_items and item not in masks[user] and user not in expected_targets):
                expected_targets[user] = {"user_id": user, "review_id": r["review_id"], "item_id": item,
                                          "timestamp": r["timestamp"], "candidate_count": len(warm_items - masks[user])}
        observed_targets = {r["user_id"]: r for r in rows[phase + "_targets"]}
        check(phase + "_first_eligible_warm_unseen_positive_target", expected_targets == observed_targets)
        expected_opinion = {r["review_id"] for r in rows["cohort_reviews"] if quality[r["review_id"]]["opinion_text_eligible"] and r.get("text_available_after_utc", r["available_after_utc"]) < cutoff}
        check(phase + "_opinion_exact_eligible_ids", expected_opinion == {r["review_id"] for r in rows[opinion_key]})
        opinion_users = {r["user_id"] for r in rows[opinion_key]}
        opinion_items = {r["item_id"] for r in rows[opinion_key]}
        candidates = [r["candidate_count"] for r in observed_targets.values()]
        item_targets = Counter(r["item_id"] for r in observed_targets.values())
        n = len(observed_targets)
        half = 1.95996398454 * math.sqrt(0.25 / n + 1.95996398454 ** 2 / (4 * n ** 2)) / (1 + 1.95996398454 ** 2 / n) if n else None
        phases[phase] = {"history_rows": len(expected_history), "positive_edges": len({(r["user_id"], r["item_id"]) for r in expected_history if r["positive_interaction"]}),
                         "target_users": n, "candidate_min": min(candidates, default=0), "candidate_max": max(candidates, default=0),
                         "candidate_mean": sum(candidates) / n if n else 0,
                         "masked_history_texts": sum(not r["text_available_for_cutoff"] for r in rows[history_key]),
                         "opinion_texts": len(rows[opinion_key]), "opinion_users": len(opinion_users), "opinion_items": len(opinion_items),
                         "opinion_negative_vote_rows": sum(not r["positive_interaction"] for r in rows[opinion_key]),
                         "target_users_with_eligible_opinion_text": len(set(observed_targets) & opinion_users),
                         "target_games": len(item_targets), "largest_target_game_share": max(item_targets.values(), default=0) / n if n else 0,
                         "one_user_recall_change_percentage_points": 100 / n if n else None,
                         "illustrative_worst_case_independent_binomial_95pct_half_width": half,
                         "uncertainty_note": "Illustration at hit probability 0.5 using Wilson intervals, not measured Recall/NDCG, not model-difference power or a probability-sample guarantee."}
    cohort_rows = rows["cohort_reviews"]
    normalized_counts = Counter(" ".join(r["text"].casefold().split()) for r in cohort_rows)
    item_edges = Counter(r["item_id"] for r in rows["train_reviews"] if r["positive_interaction"])
    total_edges = sum(item_edges.values())
    row_flow = Counter()
    for r in raw.values():
        reason = ("non_cohort_user" if r["user_id"] not in cohort else
                  "selected_user_before_observation_window" if r["event_time_lower_utc"] < start else
                  "selected_user_unavailable_by_observation_end" if r["available_after_utc"] >= end else "retained")
        row_flow[reason] += 1
    summary = {"audited_at_utc": utc_now(), "dataset": dataset.relative_to(ROOT).as_posix() if dataset.is_relative_to(ROOT) else dataset.name,
               "snapshot_sha256": hashlib.sha256((dataset / "snapshot_manifest.json").read_bytes()).hexdigest(),
               "semantic_checks_passed": not errors, "checks": checks, "errors": errors,
               "users": len(cohort), "reviews": len(cohort_rows), "games": len({r["item_id"] for r in cohort_rows}),
               "source_to_cohort_row_flow": dict(row_flow),
               "positive_reviews": sum(r["positive_interaction"] for r in cohort_rows),
               "negative_reviews": sum(not r["positive_interaction"] for r in cohort_rows),
               "negative_review_share": sum(not r["positive_interaction"] for r in cohort_rows) / len(cohort_rows),
               "short_review_share": sum(len(r["text"].split()) < 20 for r in cohort_rows) / len(cohort_rows),
               "blank_reviews": sum(not r["text"].strip() for r in cohort_rows),
               "repeated_normalized_text_groups": sum(count > 1 for count in normalized_counts.values()),
               "excess_repeated_text_rows": sum(count - 1 for count in normalized_counts.values() if count > 1),
               "date_precision_counts": dict(Counter(r["timestamp_precision"] for r in cohort_rows)),
               "assumed_unedited_ui_records": sum(r.get("edit_time_status") == "not_shown_assumed_unedited" for r in cohort_rows),
               "missing_edit_status_records": sum(r.get("edit_time_status") is None for r in cohort_rows),
               "train_top_five_item_edge_share": sum(count for item, count in item_edges.most_common(5)) / total_edges,
               "train_graph_density": total_edges / (len(cohort) * len(item_edges)),
               "phases": phases, "ranking_metrics_computed": False, "frozen_inputs_modified": False,
               "approval_status": "technical_audit_only_requires_human_source_and_evaluation_owner_acceptance"}
    write_json(output / "semantic_audit.json", summary)
    lines = ["# Independent semantic data audit", "", f"Checks: {'PASS' if not errors else 'FAIL'}. Users/reviews/games: {len(cohort)}/{len(cohort_rows)}/{summary['games']}.",
             "", "Checks independently reconstruct cohort eligibility, full history IDs, original-field fidelity, masked text, all prior seen games, first warm unseen positive targets and both opinion text views. No rows were removed, model trained, ranking metric computed or human approval supplied.", ""]
    lines += [f"- {name}: {'PASS' if passed else 'FAIL'}" for name, passed in checks.items()]
    atomic_text(output / "semantic_audit.md", "\n".join(lines) + "\n")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.dataset_dir, args.output_dir)
    print(json.dumps({"checks_passed": result["semantic_checks_passed"], "errors": result["errors"], "phases": result["phases"]}, indent=2))
    raise SystemExit(0 if result["semantic_checks_passed"] else 1)
