# Steam data collection and preparation

The study collects public Steam reviews for a fixed catalogue of 100 games. Seed
reviews identify candidate reviewers; public profile histories provide additional
user?game interactions. The collector prioritizes users with seed evidence across
multiple training-period games and uses a deterministic tie-break. A ten-page
profile limit bounds collection; profile status and request outcomes are recorded.

The selected cohort requires an accessible complete listing, an eligible seed and
at least three distinct positive catalogue games before the validation cutoff. A
future target is not required for cohort membership. Review identifiers, votes,
user?game pairs and dates are validated before creating the data views. Short,
blank and negative reviews are retained as interactions when otherwise eligible.
The sample represents selected active reviewers with accessible histories, not
all Steam users.

The study dataset is stored in
[`outputs/steam_history_reserve_handoff_20261209/`](../outputs/steam_history_reserve_handoff_20261209/):

| File | Contents |
| --- | --- |
| `cohort_reviews.jsonl` | 9,782 selected reviews from 1,347 users and 100 games |
| `train_reviews.jsonl` | Historical view for validation |
| `refit_reviews.jsonl` | Historical view for test refitting |
| `validation_targets.jsonl`, `test_targets.jsonl` | Eligible held-out targets |
| `seen_items_before_validation.jsonl`, `seen_items_before_test.jsonl` | Games to exclude from each candidate set |
| `review_quality.jsonl`, `text_quality_audit.json` | Text and record quality checks |
| `snapshot_manifest.json`, `split_manifest.json` | Collection and split metadata |

Collection code is in `scripts/steam_crawler.py`,
`scripts/steam_history_sampler.py` and `scripts/build_history_dataset.py`.
Commands and options are available through each script's `--help` option. The
tracked dataset is fixed; running the collector would make new network requests
and is not required to inspect the report or reproduce the EDA.

See the [EDA](../reports/eda/Snapshot2_EDA.md),
[evaluation contract](evaluation_contract.md) and [privacy note](public_data_privacy.md)
for analysis, evaluation and export details.
