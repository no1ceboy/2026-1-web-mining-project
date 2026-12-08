# Member 2: cleaning, evaluation, and integration

Owner: Nguyễn Ngọc Minh. Read [shared coordination](README.md). Freeze deadline: December 10, 18:00.

## Purpose and scope

Provide trustworthy data and one evaluation procedure for every recommender. Own derived data, quality auditing, chronological splits, candidate rules, the Popularity baseline, and final integration. Member 1 owns raw acquisition; do not silently edit raw observations.

## Inputs and existing implementation

Use each stable snapshot from Member 1, docs/evaluation_contract.md, src/webmining/evaluation.py, scripts/audit_history_quality.py, scripts/run_popularity_baseline.py, and scripts/build_history_dataset.py. Begin with outputs/steam_history_v3 while the larger collection runs.

Check script help before using a different dataset: some tools default to the pilot paths. Add explicit input/output parameters where necessary and ensure every derived report identifies its actual input. Preserve the old report and data.

## Start now

1. Prepare the quality audit against the pilot and identify hardcoded paths.
2. Define the new data handoff: input file hashes, output paths, review/user/game counts, exclusions and split metadata.
3. Implement separate opinion-text exports for the validation and test cutoffs. The old text file contains only the earlier history.
4. Publish a preliminary cleaned batch and split for Member 3's runtime and integration development.
5. On Dec 10 audit the full collected snapshot, approve the split, and freeze the files and hashes.

## Cleaning decisions

Check required IDs, duplicate review IDs, repeated user-game pairs, Boolean feedback, valid dates, text encoding, empty text, and join consistency. Resolve actual duplicate records with a documented deterministic rule. Preserve source timestamps, edited dates, and collection dates.

Flag short text, repeated phrases, suspicious promotional content, and uncertain language/date evidence. Do not automatically label these as spam. Keep negative, short, and non-English reviews for interactions; text mining has separate eligibility rules.

Report before/after counts and exclusion reasons for each operation. Overlapping flags must not be added as if they were disjoint exclusions.

## Shared evaluation rules

Use unique earlier positive user-game pairs for graph edges and Popularity counts. Exclude every previously reviewed game from candidates, including negative reviews. A missing review is unknown feedback.

Use the shared evaluator's target selection and warm-game candidate rule. All methods receive identical user sets, targets, candidate sets, and tie rules. Validation uses earlier training history; test models refit on permitted history before the test period. Enforce conservative text availability for edited or date-uncertain reviews.

Export opinion records for each cutoff with review_id, hashed user_id, item_id, source text, vote, and availability information. Do not derive aspect sentiment from the overall vote.

## Metrics and deliverables

Publish:
- Input/raw and retained counts: reviews, users, games, positive/negative labels, duplicate/blank/uncertain records.
- Validation/test user counts, positive graph edges, candidate range, and usable text counts.
- Manifest and hashes, split decision, immutable derived views, and exact build commands.
- Popularity Recall@10/20 and NDCG@10/20 from the shared evaluator.
- Opinion input files for both dates and an explanation of exclusions.

With one target per user, Recall@K is the fraction whose target appears in the first K games. NDCG gives more credit to a higher-ranked target. Provide per-user results or coordinate their export with Member 3 so paired uncertainty can be calculated.

## Acceptance and handoff

The loader verifies file hashes and can reproduce the same evaluation users and candidates. The historical target review and future text do not enter its own prediction. All changes to published data require a new version and explicit notice to other owners.

Send Members 3 and 4 the frozen dataset paths, hashes, cutoffs, input types, counts, and known issues by Dec 10, 18:00. Check their final runs name the same snapshot. Coordinate report integration on Dec 12 and review the repository's front-page instructions and result links.

## Report contribution

Write preparation and evaluation sections, including actual filtering decisions and the common comparison protocol. Collect each owner's verified tables and explain sample scope without inventing completed checks.
