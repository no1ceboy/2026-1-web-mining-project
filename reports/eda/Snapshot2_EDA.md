# Exploratory data analysis: Steam Snapshot 2

## Purpose and scope

This analysis describes the dataset used in the group's recommendation and
opinion-mining experiments. It checks the balance and quality of the review
records, the amount of training history per user, and the concentration of
reviews across games. Its findings help interpret the model results; they do not
change the sample, training split or model settings.

The main view is `outputs/steam_history_reserve_handoff_20261209/cohort_reviews.jsonl`:
9,782 observed reviews from 1,347 selected users and 100 games. For training
history sizes we use `train_reviews.jsonl`, the earlier validation-training view.
These are different views and their counts should not be mixed. The cohort
requires complete observed profiles and at least three distinct positive training
games; it is not a random sample of Steam users or all reviewers. Reviews of
games outside the fixed catalogue are outside this analysis.

## Main findings

| Measure | Observed result | Interpretation |
|---|---:|---|
| Positive / negative review votes | 9,187 / 595 (93.9% / 6.1%) | The observed interaction sample is highly positive; negative evidence is relatively sparse. |
| Blank text | 68 reviews | A blank text can still contribute an interaction, but not a text opinion. |
| Text shorter than 20 whitespace tokens | 7,540 / 9,782 (77.1%) | The 20-token opinion screen removes a large share of texts; short reviews are retained for the interaction graph where otherwise eligible. |
| Median / 90th-percentile length | 6 / 49 tokens | Most reviews are short, but there is a longer tail; the 90th percentile uses nearest rank. |
| Median length, positive / negative | 6 / 15 tokens | In this selected cohort, negative reviews tend to be longer. This is descriptive, not a causal finding. |
| Share reaching 20 tokens, positive / negative | 1,989 / 9,187 (21.7%) / 253 / 595 (42.5%) | Length screening alone keeps different proportions by vote. Language and time rules further restrict opinion candidates. |
| Users with 3 / 4–5 / 6–9 / 10+ positive training games | 460 / 482 / 311 / 94 | The selected cohort has usable multi-game histories, but the minimum of three is imposed by selection. |
| Training-history degree median and range | 4; 3–26 positive games | Many selected users still have relatively limited history for collaborative learning. |
| Reviews per game, min / median / max | 12 / 79 / 334 | Review coverage is uneven across the 100-game catalogue. |
| Share of cohort reviews in the 10 most-reviewed games | 25.8% | Some games receive more evidence than others; this motivates a popularity baseline and subgroup analysis. |
| Duplicate review IDs / repeated user–game pairs | 0 / 0 | The checks pass for this snapshot; they do not establish authenticity of every review. |

The selected cohort contains 4,499 reviews with displayed/proxy year 2023,
46.0% of the cohort. These counts are shaped by the training-period seed and
cohort selection, temporal bounds, accessible profiles and source dates; they
should not be interpreted as a platform-wide time trend. Some source dates are
only precise to the day and missing displayed edit dates are assumed rather than
verified.

## Visualizations and reproduction

The figure [snapshot2_eda.pdf](../figures/snapshot2_eda.pdf) shows vote balance,
review-length bins, positive training games per selected user and review
concentration across games. The numeric summary is recorded in
[snapshot2_eda_summary.json](snapshot2_eda_summary.json), including the SHA-256
hash of the cohort input.

From the project root, with Python and Matplotlib installed:

```powershell
python scripts/analyze_snapshot2_eda.py
```

The script reads existing snapshot files, recomputes the statistics and writes the
summary and figure. It checks the main cohort counts against the existing quality
audit and verifies unique review IDs, user–game pairs, and the training-degree
minimum. It does not crawl new data or train models.

## Data-collection pipeline

1. Start with the fixed catalogue of 100 Steam games and obtain historical seed
   reviews via Steam's public review API.
2. Identify candidate reviewers from positive English seeds before the validation
   cutoff; prioritize users with seed evidence in more training games, breaking
   ties with a deterministic hash.
3. Fetch accessible public review-history pages for prioritized users, with a
   ten-page profile limit and logged request/profile outcomes. This snapshot
   attempted 4,133 profiles and collected 17,070 in-catalogue source rows.
4. Select users with a complete observed listing and at least three distinct
   positive catalogue games in training. Validate records and apply the observation
   window; the resulting cohort has 1,347 users and 9,782 reviews.
5. Build chronological training, refit, validation and test views; separately apply
   text, language and availability rules for opinion features. User IDs in the
   public export are hashed, and the documented text redactions remain in place.

The fixed-budget extension inherits its earlier acquisition lineage; its stopping
policy and limits are recorded in the snapshot manifest. Collection counts and
profile outcomes describe this run rather than a representative sample of Steam.
