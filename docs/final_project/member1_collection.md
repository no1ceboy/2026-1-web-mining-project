# Steam Data Collection and Source Evidence

Read [shared coordination](README.md) first. Final handoff deadline: December 10,
18:00 UTC+7. The owner restored the original team plan on December 9; the expanded
2,200-user/20,000-review controller is retired and must not be resumed.
After requesting branch submission, the owner separately authorized a backup
extension. Its [fixed reserve plan](../reserve_collection.md) permits at most 500
additional profiles / 1,500 additional requests, with the same deadline. The
retired source stays closed and the current handoff stays immutable.

## Active team requirements

- Fixed 100-game catalogue and the existing historical windows.
- Aim for **1,000 eligible users** and **approximately 10,000 reviews**. Review
  count is a planning estimate; preserve whole histories instead of forcing it.
- Minimum planning coverage: **500 users, 100 validation users, 100 test users**,
  each with more than 20 candidates. These are planning targets, not guarantees.
- A selected user has at least three distinct positive training games and a
  complete observed accessible history. Individual selection uses training
  evidence and does not require a future positive review or held-out target.
- Original full_v1 template: at most 4,000 profiles and 6,000 HTTP attempts, with
  two seconds between requests. Stop at limits and report unmet targets.

## Current handoff and provenance

Collection stopped safely on December 9 at the end of a batch. The
[team handoff](../../outputs/steam_history_team_handoff_20261209/) has **1,216 users,
8,907 retained reviews, 100 observed games, 513 validation and 366 test users**.
The user target and original minimum numerical gate are met. Review count is
reported as 8,907; it is not rounded or fabricated into 10,000.

Source acquisition used the previously authorized expanded full_v2 plan: 3,633
profiles and 7,590 HTTP attempts. That exceeds the original 6,000-attempt template.
Keep its actual version, configuration, discovery depth and provenance; do not
relabel it as a literal full_v1 run. The former expanded controller remains closed. The
[closeout review](../../outputs/repository_audit/team_plan_closeout.json) compares
it with the original plan without changing protected source files or hashes.

## Completed technical work and remaining human decisions

Independent QA has verified source hashes, cohort membership, chronological views,
seen masks, first eligible targets and opinion exports: 19 check groups passed.
The shared loader and graph preflight read both splits. Thirty independent live
source comparisons passed (the original 20 plus ten risk cases); machine checks
do not fill human labels. The [acquisition report](../../reports/data_acquisition_team_handoff.md)
and [data dictionary and explanation](../team_handoff_explained_vi.md) are prepared.

1. The collection owner completes the 20-review source check: game, vote,
   creation/edit date, text, language and meaningfulness. Use the private form
   `%LOCALAPPDATA%/WebMining/private_sampling/team_handoff_human_review_20261209.html`,
   inspect each review and download the completed CSV. Update only human fields
   in the handoff's `source_spotcheck_template.csv`; keep private HTML outside Git.
2. The evaluation owner reviews the [freeze proposal](../../outputs/handoff_readiness_20261209/freeze_proposal.json)
   and records acceptance or requested changes. The source audit retains the
   historical expanded gate's false result: register a new approved evaluation
   manifest for the original team gate, without altering protected source hashes.
   Existing runners require `--pilot-smoke` for development until that registration;
   smoke outputs are not final benchmark results.

The [task matrix](../../outputs/handoff_readiness_20261209/task_status.csv) separates
these decisions from the other owners' aspect labeling and final model experiments.

Keep negative, short, blank and non-English interactions. Opinion analysis may
apply separate text rules. Report incomplete/private/truncated profiles. Do not
mix in the old per-game quota sample, select users using future targets, or edit
protected rows/hashes to make a check pass. Versioned privacy redactions preserve
an encrypted original and must be declared in downstream text evidence.

## Original template commands (reference)

These document the original interface; they are not an instruction to begin a
second crawl after this handoff. Preserve the already-collected source.

```powershell
python scripts/steam_history_sampler.py --config configs/steam_history_sampling_full_v1.json --output-dir outputs/steam_history_full_v1 --max-profiles-per-run 100 --stop-at-utc 2026-12-10T11:00:00Z
python scripts/build_history_dataset.py --output-dir outputs/steam_history_full_v1
```

Current active requirements are recorded in
[active_collection_plan.json](../../configs/active_collection_plan.json).
