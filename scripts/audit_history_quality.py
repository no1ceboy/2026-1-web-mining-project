"""Audit cohort interaction and review-text quality without altering source rows."""

from __future__ import annotations

from collections import Counter, defaultdict
import argparse
import hashlib
import json
from math import ceil
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "outputs/steam_history_v3"


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def _relative_dir_str(path: Path) -> str:
    resolved = path.resolve()
    root_resolved = ROOT.resolve()
    try:
        return resolved.relative_to(root_resolved).as_posix()
    except ValueError:
        return str(path)


def _feedback_counts(rows: list[dict]) -> dict[str, int]:
    return {
        "positive": sum(row.get("positive_interaction") is True for row in rows),
        "negative": sum(row.get("positive_interaction") is False for row in rows),
    }


def build_audit(data_dir: Path = DATA_DIR) -> dict:
    cohort = read_jsonl(data_dir / "cohort_reviews.jsonl")
    quality = read_jsonl(data_dir / "review_quality.jsonl")
    opinion_candidates = read_jsonl(data_dir / "opinion_train_candidates.jsonl")
    refit_path = data_dir / "opinion_refit_candidates.jsonl"
    opinion_refit_candidates = read_jsonl(refit_path) if refit_path.is_file() else []

    review_ids = [row["review_id"] for row in cohort]
    quality_ids = [row["review_id"] for row in quality]
    if len(set(review_ids)) != len(review_ids):
        raise ValueError("Duplicate review_id in cohort_reviews.jsonl")
    if len(set(quality_ids)) != len(quality_ids):
        raise ValueError("Duplicate review_id in review_quality.jsonl")

    quality_by_id = {row["review_id"]: row for row in quality}
    if set(review_ids) != set(quality_by_id):
        raise ValueError("review_quality.jsonl does not cover exactly the cohort review IDs")
    cohort_id_set = set(review_ids)
    opinion_ids = [row["review_id"] for row in opinion_candidates]
    if len(set(opinion_ids)) != len(opinion_ids) or not set(opinion_ids) <= cohort_id_set:
        raise ValueError("Opinion candidates contain duplicate or out-of-cohort review IDs")

    refit_opinion_ids = [row["review_id"] for row in opinion_refit_candidates]
    if len(set(refit_opinion_ids)) != len(refit_opinion_ids) or not set(refit_opinion_ids) <= cohort_id_set:
        raise ValueError("Opinion refit candidates contain duplicate or out-of-cohort review IDs")

    by_user_item_review_ids = defaultdict(list)
    by_user_item_labels = defaultdict(set)
    feedback_disagreements = 0
    for row in cohort:
        pair = (row["user_id"], row["item_id"])
        by_user_item_review_ids[pair].append(row["review_id"])
        by_user_item_labels[pair].add(row["positive_interaction"])
        if row.get("source_feedback") is not row["positive_interaction"]:
            feedback_disagreements += 1
    repeated_user_item_pairs = sum(len(review_ids) > 1 for review_ids in by_user_item_review_ids.values())
    conflicting_user_item_pairs = sum(len(labels) > 1 for labels in by_user_item_labels.values())

    texts = [str(row.get("text") or "") for row in cohort]
    token_counts = [len(text.split()) for text in texts]
    normalized_counts = Counter(normalize_text(text) for text in texts)
    repeated_text_counts = [count for count in normalized_counts.values() if count > 1]
    quality_fields = Counter(row.get("detected_language", "missing") for row in quality)
    opinion_set = set(opinion_ids)
    refit_opinion_set = set(refit_opinion_ids)

    sample_by_norm: dict[str, str] = {}
    for text in texts:
        norm = normalize_text(text)
        if norm and norm not in sample_by_norm:
            sample_by_norm[norm] = re.sub(r"\s+", " ", text).strip()
    top_repeated = [
        {"count": count, "sample": sample_by_norm[norm][:120]}
        for norm, count in normalized_counts.most_common()
        if norm and count > 1
    ][:10]

    checks = {
        "rows": len(cohort),
        "unique_review_ids": len(set(review_ids)),
        "unique_users": len({row["user_id"] for row in cohort}),
        "unique_items": len({row["item_id"] for row in cohort}),
        "positive_reviews": sum(row["positive_interaction"] is True for row in cohort),
        "negative_reviews": sum(row["positive_interaction"] is False for row in cohort),
        "blank_texts": sum(not text.strip() for text in texts),
        "short_texts_under_20_tokens": sum(count < 20 for count in token_counts),
        "median_tokens": statistics.median(token_counts) if token_counts else 0,
        "p90_tokens_nearest_rank": sorted(token_counts)[max(0, ceil(0.9 * len(token_counts)) - 1)] if token_counts else 0,
        "opinion_train_candidates": len(opinion_candidates),
        "opinion_refit_candidates": len(opinion_refit_candidates),
        "opinion_train_unique_users": len({row["user_id"] for row in opinion_candidates}),
        "opinion_refit_unique_users": len({row["user_id"] for row in opinion_refit_candidates}),
        "quality_language_counts": dict(sorted(quality_fields.items())),
        "repeated_user_item_pairs": repeated_user_item_pairs,
        "conflicting_feedback_user_item_pairs": conflicting_user_item_pairs,
        "source_feedback_mapping_disagreements": feedback_disagreements,
        "normalized_text_groups_repeated": len(repeated_text_counts),
        "excess_rows_in_repeated_text_groups": sum(count - 1 for count in repeated_text_counts),
        "largest_normalized_text_repeat_count": max(repeated_text_counts, default=1),
        "author_quote_marker_rows": sum(bool(re.search(r"Originally posted by\s*author", text, re.I)) for text in texts),
        "intro_or_conclusion_heading_rows": sum(bool(re.search(r"(?im)^\s*(Introduction|Conclusion)\s*$", text)) for text in texts),
        "promotional_phrase_signal_rows": sum(bool(re.search(
            r"(?i)critically acclaimed|captivating narrative|immersive experience|game of the year", text
        )) for text in texts),
        "opinion_candidate_ids_in_cohort": len(opinion_set & cohort_id_set),
        "opinion_candidate_quality_flags_consistent": all(
            quality_by_id[review_id].get("opinion_text_eligible") is True
            and quality_by_id[review_id].get("available_before_validation_cutoff") is True
            for review_id in opinion_set
        ),
        "opinion_refit_candidate_ids_in_cohort": len(refit_opinion_set & cohort_id_set),
        "opinion_refit_candidate_quality_flags_consistent": all(
            quality_by_id[review_id].get("opinion_text_eligible") is True
            and quality_by_id[review_id].get("available_before_test_cutoff") is True
            for review_id in refit_opinion_set
        ),
        "quality_rows_match_cohort_ids": set(review_ids) == set(quality_by_id),
        "feedback_mapping_clean": feedback_disagreements == 0,
    }

    split_manifest_path = data_dir / "split_manifest.json"
    split_sha = (
        hashlib.sha256(split_manifest_path.read_bytes()).hexdigest()
        if split_manifest_path.is_file()
        else None
    )
    diagnostics: dict = {
        "source_dataset_dir": _relative_dir_str(data_dir),
        "source_split_manifest_sha256": split_sha,
        "timestamp_precision_counts": dict(sorted(Counter(str(row.get("timestamp_precision", "missing")) for row in cohort).items())),
        "edit_time_status_counts": dict(sorted(Counter(str(row.get("edit_time_status", "missing")) for row in cohort).items())),
        "opinion_train_feedback_counts": _feedback_counts(opinion_candidates),
        "opinion_refit_feedback_counts": _feedback_counts(opinion_refit_candidates),
        "top_repeated_normalized_texts": top_repeated,
    }
    sampling_audit_path = data_dir / "sampling_audit.json"
    if sampling_audit_path.is_file():
        sampling_audit = json.loads(sampling_audit_path.read_text(encoding="utf-8"))
        diagnostics["funnel"] = {
            "seed_users": sampling_audit.get("seed_users"),
            "profiles_attempted": sampling_audit.get("profiles_attempted"),
            "discovered_reviews": sampling_audit.get("discovered_reviews"),
            "selected_users": sampling_audit.get("selected_users"),
            "selected_reviews": sampling_audit.get("selected_reviews"),
            "cohort_exclusion_counts": sampling_audit.get("cohort_exclusion_counts"),
            "validation_target_users": sampling_audit.get("validation", {}).get("eligible_target_users"),
            "test_target_users": sampling_audit.get("test", {}).get("eligible_target_users"),
            "opinion_train_candidates": len(opinion_candidates),
            "opinion_refit_candidates": len(opinion_refit_candidates),
        }

    return {
        "dataset_version": json.loads((data_dir / "sampling_manifest.json").read_text(encoding="utf-8"))["settings"]["dataset_version"],
        "scope": "Descriptive quality flags only; no automatic spam or authenticity labels are assigned.",
        "checks": checks,
        "diagnostics": diagnostics,
    }


def render_markdown(audit: dict) -> str:
    c = audit["checks"]
    d = audit.get("diagnostics", {})
    lines = [
        f"# {audit['dataset_version']}: cleaning and text-quality audit",
        "",
        "This audit reports structural and text signals without modifying or removing any source row. Text-pattern counts are screening flags, not proof of spam or inauthentic reviews.",
        "",
        "| Check | Value |",
        "| --- | ---: |",
        f"| Cohort review rows | {c['rows']} |",
        f"| Unique review IDs | {c['unique_review_ids']} |",
        f"| Unique users / games | {c['unique_users']} / {c['unique_items']} |",
        f"| Positive / negative feedback | {c['positive_reviews']} / {c['negative_reviews']} |",
        f"| Blank text | {c['blank_texts']} |",
        f"| Text under 20 tokens | {c['short_texts_under_20_tokens']} |",
        f"| Median / 90th-percentile token count | {c['median_tokens']} / {c['p90_tokens_nearest_rank']} |",
        f"| Training-time opinion candidates (val) | {c['opinion_train_candidates']} ({c.get('opinion_train_unique_users', 0)} users) |",
        f"| Refit-time opinion candidates (test) | {c.get('opinion_refit_candidates', 0)} ({c.get('opinion_refit_unique_users', 0)} users) |",
        f"| Repeated user-game pairs | {c['repeated_user_item_pairs']} |",
        f"| Conflicting feedback pairs | {c['conflicting_feedback_user_item_pairs']} |",
        f"| Source/normalized feedback disagreements | {c['source_feedback_mapping_disagreements']} |",
        f"| Repeated normalized-text groups / excess rows | {c['normalized_text_groups_repeated']} / {c['excess_rows_in_repeated_text_groups']} |",
        f"| Largest repeated-text group | {c['largest_normalized_text_repeat_count']} rows |",
        f"| Rows with 'Originally posted by author' marker | {c['author_quote_marker_rows']} |",
        f"| Rows with Introduction/Conclusion heading | {c['intro_or_conclusion_heading_rows']} |",
        f"| Rows matching promotional-language signals | {c['promotional_phrase_signal_rows']} |",
        "",
        f"Detected-language counts: `{json.dumps(c['quality_language_counts'], ensure_ascii=False, sort_keys=True)}`.",
        "",
    ]
    if d:
        lines.extend([
            "## Timestamp, edit-status, and opinion breakdown",
            "",
            f"- Timestamp precision counts: `{json.dumps(d.get('timestamp_precision_counts', {}), ensure_ascii=False, sort_keys=True)}`",
            f"- Edit-time status counts: `{json.dumps(d.get('edit_time_status_counts', {}), ensure_ascii=False, sort_keys=True)}`",
            f"- Opinion train feedback: `{json.dumps(d.get('opinion_train_feedback_counts', {}), ensure_ascii=False, sort_keys=True)}`",
            f"- Opinion refit feedback: `{json.dumps(d.get('opinion_refit_feedback_counts', {}), ensure_ascii=False, sort_keys=True)}`",
            "",
        ])
        funnel = d.get("funnel")
        if funnel:
            lines.extend([
                "## Cohort funnel",
                "",
                "| Stage | Count |",
                "| --- | ---: |",
                f"| Seed users discovered | {funnel.get('seed_users')} |",
                f"| Profiles attempted | {funnel.get('profiles_attempted')} |",
                f"| Discovered in-catalog reviews | {funnel.get('discovered_reviews')} |",
                f"| Selected cohort users | {funnel.get('selected_users')} |",
                f"| Selected cohort reviews | {funnel.get('selected_reviews')} |",
                f"| Validation target users | {funnel.get('validation_target_users')} |",
                f"| Test target users | {funnel.get('test_target_users')} |",
                f"| Opinion candidates (val / test) | {funnel.get('opinion_train_candidates')} / {funnel.get('opinion_refit_candidates')} |",
                "",
            ])
        top_rep = d.get("top_repeated_normalized_texts", [])
        if top_rep:
            lines.extend([
                "## Top repeated normalized texts",
                "",
                "| Count | Sample (truncated) |",
                "| ---: | --- |",
            ])
            for entry in top_rep:
                safe_sample = str(entry["sample"]).replace("|", "\\|")
                lines.append(f"| {entry['count']} | `{safe_sample}` |")
            lines.append("")

    lines.extend([
        "## Interpretation",
        "",
        "- Repeated review IDs or feedback mismatches are structural errors; this snapshot has none if the corresponding counts are zero.",
        "- Repeated user-game pairs should be inspected before graph construction. Repeated text alone is not a duplicate rule: different users can independently post the same short phrase.",
        "- Short and blank reviews remain valid interaction evidence. They should be omitted from opinion extraction where the registered text-quality rule requires it, not deleted from the graph history.",
        "- Templated-language signals identify records for human source/content review; do not automatically delete or call them fake.",
        "- The separate 20-row public-source/date/content spot-check remains necessary before historical text availability or opinion validity is claimed.",
        "",
    ])
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, default=DATA_DIR)
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Optional directory to write text_quality_audit.json/.md without modifying --dataset-dir.",
    )
    args = parser.parse_args()
    audit = build_audit(args.dataset_dir)
    out_dir = args.output_dir or args.dataset_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "text_quality_audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "text_quality_audit.md").write_text(render_markdown(audit), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
