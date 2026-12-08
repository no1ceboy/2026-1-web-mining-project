# Group 9: final-project coordination

Deadline: 13 December 2026. All schedule times are Asia/Bangkok.

## Objective

Use public Steam reviews to compare game recommendation methods, identify aspects reviewers criticize, and measure whether aspect opinions improve LightGCN. Retain the current 100-game catalogue and the common chronological evaluator. Final deliverables are code, documented data, experiment results, report, and presentation.

## Assignment

| Owner | Guide | Required output |
|---|---|---|
| Member 1 | [Collection](member1_collection.md) | Versioned user histories and source checks |
| Member 2 / project lead | [Cleaning and evaluation](member2_cleaning_evaluation.md) | Audited snapshot, common split, text exports, Popularity |
| Member 3 | [Recommendation](member3_recommendation.md) | PPR, LightGCN, and opinion-combined comparison |
| Member 4 | [Opinion mining](member4_opinion_mining.md) | Human labels, extractor evaluation, opinion scores and complaint analysis |

Roles refer to the group's existing assignments. Member 2 is Nguyễn Ngọc Minh. The other role-to-name assignments should follow the team's existing agreement.

## Starting in parallel

The integration branch codex/final-project-plan includes the progress-report work, graph models, opinion tools, and these instructions. Members with existing work must commit it first, fetch origin, and integrate this branch without resetting or discarding their changes. New work may start from this branch on separate member branches.

Member 1 starts collection. Member 2 builds checks and text exports against the existing pilot. Member 3 prepares training runs and opinion integration against that pilot. Member 4 labels existing development reviews and prepares extraction. A preliminary training run is for development; final results require retraining on the frozen snapshot.

The current pilot has 54 users and 554 reviews, with 22 validation and 23 test users. The existing 10,000-review per-game sample is separate and must not be inserted into the history dataset. Human labels and combined ranking results are not yet recorded. These statements reflect repository evidence, not unpublished member work.

## Shared interfaces

- Member 1 publishes new collection snapshots; never overwrites files another member is reading.
- Member 2 owns the final dataset manifest, hashes, exclusions, target users, candidate games, and historical-availability rules.
- Shared IDs: review_id, hashed user_id, item_id. Preserve source fields and timestamp meaning; document types. Opinion item_id is a string.
- Member 2 supplies opinion text separately for the validation and test prediction dates, plus review IDs and evidence text.
- Member 4 supplies user_id, item_id, split, O, and availability/coverage information. Missing O means fallback, not a zero opinion score.
- Member 3 joins those scores onto the evaluator's candidate list. All methods use the same users, targets, seen-game exclusions, and tie handling.
- Every result records dataset hash/version, code commit, configuration, seed, command, software/hardware, runtime, and output paths.

Retain the current 1 January 2024 validation and 1 January 2025 test cutoffs unless an explicitly documented protocol revision is made before model comparison. Test-side graph and opinion inputs may use permitted history before the test cutoff. No future interaction or later edit enters an earlier prediction.

## Calendar and acceptance gates

| Date | Completion target |
|---|---|
| Dec 8 | First collection batch; agreed interfaces; pilot-based implementation work; annotation guide |
| Dec 9 | Measured collection yield and text coverage; larger preliminary model run; evaluation annotation assignments |
| Dec 10, 18:00 | Collection ends; Member 2 freezes the audited dataset and split; annotation reference set completed |
| Dec 11 | Validation-selected configurations and final test comparisons; figures and complaint evidence |
| Dec 12 | Report, slides, repository instructions, cross-check of numbers, rehearsal |
| Dec 13 | Final proofreading and submission before the course cutoff |

Aim for 1,000 eligible users. Existing planning thresholds are at least 500 users and 100 eligible users in each evaluation set, with more than 20 candidates per user. These are team planning targets, not statistical guarantees. Review yield on Dec 9; stop collecting on Dec 10 even if targets are missed and state the achieved scope.

For approximately 200 evaluation reviews, each member labels about 50 primary reviews. Assign 40–50 reviews for independent second labeling across the group. Member 4 assigns review IDs and coordinates disagreements. Keep development and reserved evaluation reviews separate.

## Daily communication and integration

Use two short check-ins, suggested at 12:00 and 20:00. Each member posts:
1. Completed artifact and branch/commit.
2. Counts or metrics with dataset/version.
3. Next handoff and expected time.
4. One concrete blocker, if any.

Each owner updates their report section alongside experiments. Member 2 coordinates final integration; all owners check their own numbers. Submit small reviewable changes, preserve raw observations, and avoid committing credentials, private profile lookup state, environments, or model weights.

## Completion

The final comparison includes Popularity, PPR, LightGCN, and LightGCN with opinion scores when integration succeeds. An unchanged or lower score is a valid measured outcome. If integration remains unfinished, report the three completed models and separately evaluated opinion analysis honestly. No new model family, second data source, or application is required for this sprint.
