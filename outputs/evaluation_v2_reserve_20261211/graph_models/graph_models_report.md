# Recommendation baseline results

The baseline compares Popularity, Personalized PageRank (PPR) and LightGCN on
the same chronological user?game ranking task. Validation contains 565 eligible
users and test contains 406. LightGCN results are means and sample standard
deviations over seeds 2026, 2027 and 2028.

| Split | Model | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: | ---: |
| Validation | Popularity | 0.3044 | 0.1545 | 0.5062 | 0.2057 |
| Validation | PPR | 0.3752 | 0.1931 | 0.5540 | 0.2376 |
| Validation | LightGCN | 0.3457 ? 0.0097 | 0.1859 ? 0.0064 | 0.5310 ? 0.0134 | 0.2326 ? 0.0034 |
| Test | Popularity | 0.2438 | 0.1117 | 0.4187 | 0.1556 |
| Test | PPR | 0.2660 | 0.1262 | 0.4778 | 0.1795 |
| Test | LightGCN | 0.3695 ? 0.0243 | 0.1915 ? 0.0150 | 0.5468 ? 0.0025 | 0.2358 ? 0.0083 |

For the complete comparison, including EASE, RP3? and review-aware reranking,
see the [benchmark report](../../experiments/phase3_fusion_and_final/final_benchmark_report.md).
The [metrics](graph_metrics.json) and [per-user rankings](graph_models_per_user.json)
contain the saved baseline outputs.
