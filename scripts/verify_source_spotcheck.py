"""Read-only comparison of the existing 20-review sample with public review pages.

Machine outcomes are separate from human labels. Account URLs and observed prose
stay in an HTML file outside Git; public results contain IDs, checks and hashes.
No collection is resumed and no frozen dataset/CSV is modified.
"""

import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import html
import json
import os
from pathlib import Path
import re

from bs4 import BeautifulSoup

from public_privacy_export import redact_text
from steam_crawler import ROOT, FetchError, atomic_text, read_jsonl, utc_now, write_json
from steam_history_sampler import HistoryClient, dpapi


def digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def normalized(value):
    return " ".join(value.split())


def parse_review_page(document, year):
    soup = BeautifulSoup(document, "html.parser")
    text = soup.select_one("#ReviewText, .reviewText")
    vote = soup.select_one(".ratingSummary")
    date = soup.select_one(".recommendation_date, .postedDate")
    if text is None or vote is None or date is None:
        raise ValueError("Public review elements unavailable")
    label = vote.get_text(" ", strip=True)
    if label not in {"Recommended", "Not Recommended"}:
        raise ValueError("Unrecognized public vote")
    dates = {}
    months = {name: index for index, name in enumerate(
        ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}
    for match in re.finditer(r"(Posted|Updated|Last\s+edited)\s*:?\s*(\d{1,2})\s+([A-Za-z]+)(?:,?\s+(\d{4}))?", date.get_text(" ", strip=True), re.I):
        kind, day, month, explicit_year = match.groups()
        key = "created" if kind.lower() == "posted" else "updated"
        dates[key] = int(datetime(int(explicit_year or year), months[month[:3].lower()], int(day), tzinfo=timezone.utc).timestamp())
    if "created" not in dates:
        raise ValueError("No parseable public creation date")
    ids = set(re.findall(r'''UserReview_Report\(\s*["']([0-9]+)["']''', document))
    ids.update(re.findall(r"(?:RecommendationVoteUpBtn|ReviewVoteUpBtn)([0-9]+)", document))
    links = soup.select(".game_capsule a[href], a.game_capsule[href], .responsive_review_gameinfo a[href]")
    items = {m.group(1) for link in links if (m := re.search(r"/app/([0-9]+)", link["href"]))}
    if not items:
        items = set(re.findall(r"store\.steampowered\.com/app/([0-9]+)", document))
    return {"review_ids": ids, "item_ids": items, "positive": label == "Recommended",
            "created_day": dates["created"], "updated_day": dates.get("updated", dates["created"]),
            "edit_shown": "updated" in dates, "text": text.get_text("\n", strip=True)}


def compare_record(expected, observed):
    def identity(actual, wanted):
        return "uncertain" if not actual else "pass" if actual == {wanted} else "mismatch"

    def matches_date(observed_day, expected_epoch):
        if expected["timestamp_precision"] == "second":
            return observed_day - 14 * 3600 <= expected_epoch < observed_day + 38 * 3600
        return observed_day == expected_epoch

    clean_text, _ = redact_text(observed["text"])
    dates_match = matches_date(observed["created_day"], expected["timestamp"]) and matches_date(observed["updated_day"], expected["timestamp_updated"])
    date_status = "pass" if dates_match else "mismatch"
    if dates_match and observed["edit_shown"] and expected["timestamp_precision"] == "day" and expected.get("edit_time_status") == "not_shown_assumed_unedited":
        date_status = "uncertain"
    checks = {"review_identity": identity(observed["review_ids"], expected["review_id"]),
              "game": identity(observed["item_ids"], expected["item_id"]),
              "vote": "pass" if observed["positive"] is expected["source_feedback"] else "mismatch",
              "date": date_status,
              "text": "pass" if normalized(clean_text) == normalized(expected["text"]) else "mismatch"}
    outcome = "mismatch" if "mismatch" in checks.values() else "uncertain" if "uncertain" in checks.values() else "pass"
    return {"review_id": expected["review_id"], "user_id": expected["user_id"], "item_id": expected["item_id"],
            "checks": checks, "machine_outcome": outcome,
            "expected_text_sha256": digest(normalized(expected["text"])),
            "observed_public_text_sha256": digest(normalized(clean_text)),
            "observed_creation_day_utc": observed["created_day"], "observed_update_day_utc": observed["updated_day"],
            "observed_edit_shown": observed["edit_shown"]}


def check_sample(dataset, output, sample_csv=None):
    dataset, output = Path(dataset).resolve(), Path(output).resolve()
    if output.is_relative_to(dataset):
        raise ValueError("Verification outputs must be outside the immutable dataset")
    output.mkdir(parents=True, exist_ok=True)
    if (output / "source_verification.json").exists():
        raise FileExistsError("Preserve earlier evidence; choose a new verification output directory")
    manifest = json.loads((dataset / "sampling_manifest.json").read_text(encoding="utf-8"))
    sample_csv = Path(sample_csv) if sample_csv else dataset / "source_spotcheck_template.csv"
    with sample_csv.open(encoding="utf-8", newline="") as handle:
        sample = list(csv.DictReader(handle))
    records = {row["review_id"]: row for row in read_jsonl(dataset / "cohort_reviews.jsonl")}
    private = Path(os.environ["LOCALAPPDATA"]) / "WebMining/private_sampling"
    lookup = json.loads(dpapi((private / (manifest["config_sha256"] + ".dpapi")).read_bytes(), decrypt=True))
    settings = {**manifest["settings"], "max_http_attempts": 50, "timeout_seconds": 15, "max_retries": 1}
    client = HistoryClient(settings, output / "verification_requests.jsonl", settings)
    client.check_robots()
    results, views, stop_status = [], [], None
    year = datetime.now(timezone.utc).year
    for sample_row in sample:
        row = records[sample_row["review_id"]]
        account = lookup["seeds"][row["user_id"]]["steam_id"]
        if hashlib.sha256(account.encode()).hexdigest() != row["user_id"]:
            raise ValueError("Private lookup/hash mismatch")
        url = f"https://steamcommunity.com/profiles/{account}/recommended/{row['item_id']}/?l=english"
        observed = None
        try:
            if stop_status:
                raise FetchError("Earlier source denial; remaining checks not requested", stop_status)
            if not client.robot_rules.can_fetch("WebMiningCapstone", url):
                raise FetchError("Robots disallow review path", 403)
            document = client.get(url, "source_spotcheck", row["user_id"]).decode("utf-8", "replace")
            observed = parse_review_page(document, year)
            result = compare_record(row, observed)
        except (FetchError, ValueError, KeyError) as exc:
            if isinstance(exc, FetchError) and exc.status in {401, 403, 429}:
                stop_status = exc.status
            result = {"review_id": row["review_id"], "user_id": row["user_id"], "item_id": row["item_id"],
                      "machine_outcome": "unavailable", "error_type": type(exc).__name__,
                      "http_status": getattr(exc, "status", None)}
        results.append(result)
        views.append(f"<article><h2>Review {html.escape(row['review_id'])}: {html.escape(row['item_title'])}</h2>"
                     f"<a href='{html.escape(url)}' rel='noreferrer'>Public source</a>"
                     f"<p>Machine outcome: {html.escape(result['machine_outcome'])}; {html.escape(json.dumps(result.get('checks', {})))}</p>"
                     f"<h3>Stored public text</h3><pre>{html.escape(row['text'])}</pre>"
                     f"<h3>Observed source text</h3><pre>{html.escape(observed['text'] if observed else 'Unavailable')}</pre></article>")
        write_json(output / "source_verification_progress.json", {"checked_at_utc": utc_now(), "results": results})
        print(f"Source check {len(results)}/{len(sample)}: {result['machine_outcome']}", flush=True)
    private_name = output.name + "_private_comparison.html"
    atomic_text(private / private_name, "<!doctype html><meta charset='utf-8'><title>Private source comparison</title><style>body{max-width:1100px;margin:30px auto;font-family:Arial}pre{white-space:pre-wrap}article{border-top:1px solid #aaa;padding:20px}</style><h1>Private source comparison</h1><p>Machine checks only. Human outcomes remain blank. Do not upload this page.</p>" + "\n".join(views))
    report = {"checked_at_utc": utc_now(), "method": "Automated independent public-review-page comparison; not human annotation",
              "snapshot_sha256": hashlib.sha256((dataset / "snapshot_manifest.json").read_bytes()).hexdigest(),
              "sample_csv_sha256": hashlib.sha256(sample_csv.read_bytes()).hexdigest(),
              "sample_size": len(sample), "outcome_counts": dict(Counter(row["machine_outcome"] for row in results)),
              "human_labels_modified": False, "frozen_dataset_modified": False,
              "limitations": ["Live source may have changed after collection.", "Displayed dates do not provide a guaranteed historical edit/version history.", "Language, meaningfulness and aspect labels still require human judgment."],
              "private_comparison_filename": private_name, "results": results}
    write_json(output / "source_verification.json", report)
    lines = ["# Automated source spot check", "", report["method"], "", f"Checked {len(sample)} existing source-check reviews. Outcomes: `{report['outcome_counts']}`.", "", "The protected dataset and original human-label CSV were not modified. Source identity, game, vote, day bounds and whitespace-normalized public text were checked independently of the listing parser. Inspect uncertain/mismatching records in the private comparison HTML before human sign-off.", ""]
    lines += [f"- Review {r['review_id']}: {r['machine_outcome']}; checks {r.get('checks', {})}." for r in results]
    atomic_text(output / "source_verification.md", "\n".join(lines) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--sample-csv", type=Path, help="Optional additional diagnostic sample; original human sheet remains untouched")
    args = parser.parse_args()
    report = check_sample(args.dataset_dir, args.output_dir, args.sample_csv)
    print(json.dumps({"sample_size": report["sample_size"], "outcomes": report["outcome_counts"]}))
