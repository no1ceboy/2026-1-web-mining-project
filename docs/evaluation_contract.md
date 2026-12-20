# Ranking evaluation

The task ranks games from a fixed catalogue that an existing user has not
previously reviewed. Candidate games must have at least one positive interaction
in the historical graph. For each eligible user, the target is the first later
qualifying positive review of a warm, unseen game. A missing review is not treated
as an observed dislike.

| View | Permitted history | Eligible targets | Candidate range |
| --- | --- | ---: | ---: |
| Validation | Before 1 January 2024 | 565 | 72?96 |
| Test / refit | Before 1 January 2025 | 406 | 72?97 |

All methods use the same users, target selection, candidates and descending-score
ranking with item-ID tie-breaking. Seen-game masks include previous negative
reviews. Positive interactions form graph edges; the negative-aware LightGCN
variant also uses observed negative feedback in training.

Recall@K is the fraction of users whose one target appears in the first K
positions. NDCG@K also gives higher credit to earlier positions. Results are
reported at K = 10 and 20. Stochastic LightGCN results use seeds 2026, 2027 and
2028. Paired bootstrap comparisons resample user-level differences over 2,000
replicates; they describe uncertainty for the evaluated cohort.

The review-aware reranker combines collaborative, aspect and TF-IDF/SVD content
features. User folds on validation are used to compare settings; the selected
configuration is fit on validation examples and evaluated on test. Review text
must be available before the relevant cutoff, and held-out target review IDs are
excluded from text features. The initial simple fusion experiment uses a separate
20-token English-text eligibility rule; its coverage is not the same as that of
the reranker. Earlier test results were available during development.

The shared implementation is in `src/webmining/evaluation.py`; dataset and
result files are indexed in [outputs/README.md](../outputs/README.md).
