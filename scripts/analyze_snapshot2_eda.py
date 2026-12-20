"""Reproduce descriptive EDA for the Snapshot 2 dataset used in the report.

Run from the repository root with Python and matplotlib installed:
    python scripts/analyze_snapshot2_eda.py

No rows are changed, and no model is trained or selected by this analysis.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
import hashlib
import json
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "outputs/steam_history_reserve_handoff_20261209"
FIGURES = ROOT / "reports/figures"
OUT = ROOT / "reports/eda"


def read_rows(name):
    with (DATA / name).open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def percentile_nearest(values, p):
    import math
    ordered = sorted(values)
    return ordered[max(0, math.ceil(p * len(ordered)) - 1)]


def main():
    reviews = read_rows("cohort_reviews.jsonl")
    train = read_rows("train_reviews.jsonl")
    users = {row["user_id"] for row in reviews}
    items = {str(row["item_id"]) for row in reviews}
    pairs = [(row["user_id"], str(row["item_id"])) for row in reviews]
    review_ids = [str(row["review_id"]) for row in reviews]
    lengths = [len((row.get("text") or "").split()) for row in reviews]
    votes = Counter("Positive" if r["positive_interaction"] else "Negative" for r in reviews)
    by_vote = defaultdict(list)
    for row, count in zip(reviews, lengths):
        by_vote["positive" if row["positive_interaction"] else "negative"].append(count)
    train_degree = defaultdict(set)
    for row in train:
        if row["positive_interaction"]:
            train_degree[row["user_id"]].add(str(row["item_id"]))
    degree = [len(train_degree[user]) for user in users]
    item_counts = Counter(str(row["item_id"]) for row in reviews)
    bins = [("0", lambda n: n == 0), ("1–4", lambda n: 1 <= n <= 4),
            ("5–19", lambda n: 5 <= n <= 19), ("20–49", lambda n: 20 <= n <= 49),
            ("50+", lambda n: n >= 50)]
    token_bins = {label: sum(test(n) for n in lengths) for label, test in bins}
    degree_bins = {"3": sum(n == 3 for n in degree),
                   "4–5": sum(4 <= n <= 5 for n in degree),
                   "6–9": sum(6 <= n <= 9 for n in degree),
                   "10+": sum(n >= 10 for n in degree)}
    audit = json.loads((DATA / "text_quality_audit.json").read_text(encoding="utf-8"))["checks"]
    assert len(reviews) == audit["rows"] and len(users) == audit["unique_users"]
    assert len(items) == audit["unique_items"] and sum(n < 20 for n in lengths) == audit["short_texts_under_20_tokens"]
    assert len(set(pairs)) == len(pairs) and len(set(review_ids)) == len(review_ids)
    assert min(degree) >= 3 and sum(degree_bins.values()) == len(users)
    assert sum(token_bins.values()) == len(reviews)
    out = {
        "dataset": str(DATA.relative_to(ROOT)).replace("\\", "/"),
        "cohort_sha256": hashlib.sha256((DATA / "cohort_reviews.jsonl").read_bytes()).hexdigest(),
        "scope": "9,782 selected cohort reviews; history degree uses validation training history",
        "reviews": len(reviews), "users": len(users), "games": len(items),
        "votes": dict(votes), "token_bins": token_bins,
        "token_median": statistics.median(lengths), "token_p90_nearest_rank": percentile_nearest(lengths, .90),
        "review_tokens_by_vote": {k: {"reviews": len(v), "median": statistics.median(v),
                                        "under_20": sum(n < 20 for n in v)} for k, v in by_vote.items()},
        "train_positive_degree_bins": degree_bins,
        "train_positive_degree_median": statistics.median(degree),
        "train_positive_degree_min": min(degree), "train_positive_degree_max": max(degree),
        "cohort_reviews_per_game_min": min(item_counts.values()),
        "cohort_reviews_per_game_median": statistics.median(item_counts.values()),
        "cohort_reviews_per_game_max": max(item_counts.values()),
        "cohort_top10_game_review_share": sum(sorted(item_counts.values(), reverse=True)[:10]) / len(reviews),
        "review_id_duplicates": len(review_ids) - len(set(review_ids)),
        "user_game_duplicates": len(pairs) - len(set(pairs)),
        "year_counts": dict(sorted(Counter(str(datetime.fromtimestamp(r["timestamp"], tz=timezone.utc).year) for r in reviews).items())),
    }
    OUT.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    (OUT / "snapshot2_eda_summary.json").write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                         "figure.facecolor": "white", "axes.titlesize": 11})
    fig, axes = plt.subplots(2, 2, figsize=(11.5, 7), constrained_layout=True)
    colors = ["#28578d", "#e58a58"]
    axes[0, 0].bar(votes.keys(), votes.values(), color=colors)
    axes[0, 0].set_title("A. Review votes (n = 9,782)")
    axes[0, 0].set_ylabel("Reviews")
    for i, n in enumerate(votes.values()): axes[0, 0].text(i, n + 110, f"{n:,} ({n/len(reviews):.1%})", ha="center")
    axes[0, 0].set_ylim(0, 11000)
    axes[0, 1].bar(token_bins.keys(), token_bins.values(), color="#267f89")
    axes[0, 1].set_title("B. Review length (whitespace tokens)")
    axes[0, 1].set_xlabel("Tokens per review")
    axes[0, 1].set_ylabel("Reviews")
    for i, n in enumerate(token_bins.values()): axes[0, 1].text(i, n + 45, f"{n:,}", ha="center", fontsize=8)
    axes[0, 1].set_ylim(0, max(token_bins.values()) * 1.17)
    axes[1, 0].bar(degree_bins.keys(), degree_bins.values(), color="#516b9c")
    axes[1, 0].set_title("C. Positive training games per selected user")
    axes[1, 0].set_xlabel("Distinct positive games before validation cutoff")
    axes[1, 0].set_ylabel("Selected users")
    for i, n in enumerate(degree_bins.values()): axes[1, 0].text(i, n + 5, f"{n:,}", ha="center", fontsize=8)
    axes[1, 0].set_ylim(0, max(degree_bins.values()) * 1.17)
    counts = sorted(item_counts.values(), reverse=True)
    axes[1, 1].plot(range(1, len(counts) + 1), counts, color="#c25b42", linewidth=2)
    axes[1, 1].set_title("D. Review concentration across catalogue games")
    axes[1, 1].set_xlabel("Game rank by cohort review count")
    axes[1, 1].set_ylabel("Cohort reviews per game")
    axes[1, 1].grid(axis="y", alpha=.2)
    for ax in axes.flat: ax.tick_params(labelsize=9)
    fig.savefig(FIGURES / "snapshot2_eda.pdf", bbox_inches="tight")
    fig.savefig(FIGURES / "snapshot2_eda.png", dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 3.8), constrained_layout=True)
    axes[0].bar(token_bins.keys(), token_bins.values(), color="#267f89")
    axes[0].set_title("Review length")
    axes[0].set_xlabel("Whitespace tokens per review")
    axes[0].set_ylabel("Reviews")
    axes[0].set_ylim(0, max(token_bins.values()) * 1.2)
    for i, n in enumerate(token_bins.values()):
        axes[0].text(i, n + 60, f"{n:,}", ha="center", fontsize=9)
    axes[1].bar(degree_bins.keys(), degree_bins.values(), color="#516b9c")
    axes[1].set_title("Positive training games per selected user")
    axes[1].set_xlabel("Distinct positive games")
    axes[1].set_ylabel("Selected users")
    axes[1].set_ylim(0, max(degree_bins.values()) * 1.2)
    for i, n in enumerate(degree_bins.values()):
        axes[1].text(i, n + 7, f"{n:,}", ha="center", fontsize=9)
    fig.savefig(FIGURES / "snapshot2_eda_slides.pdf", bbox_inches="tight")
    plt.close(fig)
    print(json.dumps(out, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
