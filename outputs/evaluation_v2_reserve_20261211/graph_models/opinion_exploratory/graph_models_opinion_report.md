# LightGCN with aspect-opinion fusion

This experiment combines LightGCN with a lexicon-based opinion score on the
shared chronological evaluation. The weight is selected on validation and the
base score is used where an opinion score is unavailable.

On 406 test users, the combined model has Recall@20 0.5468 and NDCG@20 0.2376.
The paired NDCG@20 change relative to LightGCN is +0.0018, with a 95% user
bootstrap interval of [-0.0018, 0.0055]. Opinion scores cover at least one
candidate for 166 users; fallback applies to 59.38% of eligible candidate pairs.
The interval includes zero.

See the [complete benchmark](../../../experiments/phase3_fusion_and_final/final_benchmark_report.md)
for the review-aware reranker and collaborative comparisons. This simple fusion
uses a different text-eligibility and scoring protocol from the reranker.
