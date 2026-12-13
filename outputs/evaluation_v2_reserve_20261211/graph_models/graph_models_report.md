# Member 3 · Steam Snapshot 2

The comparison uses the reserve snapshot selected by Member 2, with 1,347 users,
9,782 reviews, and a 100-game catalogue. It passed the registered numerical gate.
The manifest still records a pending owner sign-off and a 0/20 human source check, so
these results are provisional.

| Split | Model | Users | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| validation | Popularity | 565 | 0.3044 | 0.1545 | 0.5062 | 0.2057 |
| validation | PPR | 565 | 0.3752 | 0.1931 | 0.5540 | 0.2376 |
| validation | LightGCN (3 seeds) | 565 | 0.3457 ± 0.0097 | 0.1859 ± 0.0064 | 0.5310 ± 0.0134 | 0.2326 ± 0.0034 |
| test | Popularity | 406 | 0.2438 | 0.1117 | 0.4187 | 0.1556 |
| test | PPR | 406 | 0.2660 | 0.1262 | 0.4778 | 0.1795 |
| test | LightGCN (3 seeds) | 406 | 0.3695 ± 0.0243 | 0.1915 ± 0.0150 | 0.5468 ± 0.0025 | 0.2358 ± 0.0083 |

LightGCN values are mean ± sample standard deviation over seeds 2026, 2027, and
2028. The three training runs use the same fixed architecture and optimizer settings
carried forward from the pilot. Validation uses history permitted before 2024-01-01.
Test models refit from scratch using history permitted before 2025-01-01. Everyone
uses the shared evaluator, full eligible candidate sets, and the same item-ID tie rule.

The earlier Popularity output records the CRLF hash of the manifest. This run records the LF hash of the same committed GitHub content. Shared split hash, target counts, and all eight Popularity metric values match the Member 2 baseline.

The validated Member 4 opinion CSVs for Snapshot 2 are pending. The optional fusion
implementation has synthetic checks for the join, missing scores, score range, and
alpha-zero identity. With verified scores, it selects a common alpha on validation
NDCG@20, applies it to matched test seed runs, and reports fallback, covered-user
comparisons, and paired user bootstrap intervals.

## Interpretation and held-out ranking examples

PPR leads on validation for all four reported metrics. On test, LightGCN has
the highest mean in all four. The test gain over PPR is 0.0690 in Recall@20
and 0.0563 in NDCG@20. Recall counts held-out games that make the top 20.
NDCG also gives more credit to games that appear nearer the top.

These two anonymized cases illustrate different outcomes. The target
was a previously unseen game that the user later reviewed positively.

| Test target | Popularity rank | PPR rank | LightGCN ranks, seeds 2026 / 2027 / 2028 |
| --- | ---: | ---: | --- |
| Assassin's Creed Valhalla | 84 | 56 | 9 / 9 / 8 |
| Terraria | 1 | 1 | 21 / 21 / 31 |

The examples were selected after evaluation to show contrasting ranking
outcomes. The table above summarizes results across all 406 test users.

## Reproduce from the repository root

    python scripts/run_member3_benchmark.py --dataset-dir outputs/steam_history_reserve_handoff_20261209 --evaluation-manifest outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json --output-dir outputs/evaluation_v2_reserve_20261211/graph_models --config configs/graph_models_reserve_benchmark.json --input-commit fe779308a993306280b5c80ce85482b087315ef6

The execution was on Kaggle CPU with the repository's pinned PyTorch version.
Exact runtime, config, manifest hashes, and provenance are in the metrics JSON.
The opinion handoff directory, when available, contains validation and test CSVs
and an opinion_handoff.json with evaluation_manifest_sha256, human_validated,
and score_files_sha256 keyed by the two opinion_scores_<split>.csv names.
