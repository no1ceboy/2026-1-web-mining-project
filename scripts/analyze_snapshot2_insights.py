"""Reproduce descriptive Snapshot 2 subgroup diagnostics from saved rankings."""
import collections
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
artifact = "outputs/evaluation_v2_reserve_20261211/graph_models/graph_models_per_user.json"
saved = subprocess.check_output(["git", "show", "d64222f:" + artifact], cwd=root)
test = json.loads(saved)["splits"]["test"]
source = root / "outputs/steam_history_reserve_handoff_20261209/refit_reviews.jsonl"
records = [json.loads(line) for line in source.read_text(encoding="utf-8").splitlines()]
edges = {(row["user_id"], row["item_id"]) for row in records if row["positive_interaction"]}
item_degree = collections.Counter(item for _, item in edges)
baseline = {row["user_id"]: row for row in test["popularity"]}
ppr = {row["user_id"]: row for row in test["ppr"]}
seeds = {seed: {row["user_id"]: row for row in rows} for seed, rows in test["lightgcn"].items()}
assert len(baseline) == 406 and set(seeds) == {"2026", "2027", "2028"}
assert all(set(baseline) == set(rows) for rows in [ppr, *seeds.values()])
groups = {"at_most_50": [], "51_to_100": [], "over_100": []}
for user, row in baseline.items():
    target, = row["target_ranks"]
    degree = item_degree[target]
    groups["at_most_50" if degree <= 50 else "51_to_100" if degree <= 100 else "over_100"].append(user)
summary = {}
for name, users in groups.items():
    n = len(users)
    summary[name] = {"users": n,
                     "popularity_recall20": sum(baseline[u]["recall_at_20"] for u in users) / n,
                     "ppr_recall20": sum(ppr[u]["recall_at_20"] for u in users) / n,
                     "lightgcn_mean_recall20": sum(rows[u]["recall_at_20"] for rows in seeds.values() for u in users) / (n * len(seeds))}
paired = collections.Counter()
for user in baseline:
    a, b = bool(seeds["2026"][user]["recall_at_20"]), bool(ppr[user]["recall_at_20"])
    paired["both" if a and b else "lightgcn_only" if a else "ppr_only" if b else "neither"] += 1
result = {"source_commit": "d64222f", "test_users": len(baseline),
          "grouping": "held-out target positive degree in pre-test refit graph; post-hoc descriptive",
          "groups": summary, "paired_seed_2026": dict(paired)}
assert sum(x["users"] for x in summary.values()) == 406 and sum(paired.values()) == 406
print(json.dumps(result, indent=2))
