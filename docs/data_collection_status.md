# Steam Collection: Current Handoff and Reserve

Updated 9 December 2026, Asia/Saigon (UTC+7).
Submission branch: `member1/data-collection`.

## Current handoff

`outputs/steam_history_team_handoff_20261209/` is immutable: 1,216 eligible users,
8,907 reviews, 100 games, 513 validation and 366 test users; candidates 72-97.
All selected users have at least three positive training games. The original
1,000-user target and 500/100/100 numerical gate pass; approximately 10,000 reviews
is a soft planning target, not a quota to fabricate.

Its actual acquisition was expanded full_v2: 3,633 profiles / 7,590 HTTP attempts,
exceeding the original 6,000-attempt template. Preserve its true lineage and the
protected historical expanded-gate result; do not relabel the source as full_v1.
See [team-plan closeout](../outputs/repository_audit/team_plan_closeout.json).

## Technical work completed

- All 23 protected file hashes match; 19 independent semantic checks pass.
- Cohort/history/targets/seen masks and opinion views were reconstructed; the
  common loader and graph preflight read both splits.
- 20 original plus ten supplemental public-source comparisons matched current
  pages. Machine checks do not fill human outcomes or prove old text versions.
- 70 existing tests passed at the earlier handoff; reserve-policy validation is
  recorded separately when that extension is prepared.
- [Acquisition report](../reports/data_acquisition_team_handoff.md),
  [Vietnamese task/data explanation](team_handoff_explained_vi.md), and
  [freeze proposal](../outputs/handoff_readiness_20261209/freeze_proposal.json)
  are prepared.

## Text eligibility

At least 20 whitespace tokens, detected English with langdetect score >=0.90,
within the cohort/observation window, and text availability strictly before
2024-01-01 for training. The detector score is not calibrated accuracy and the
rule is not a meaningfulness/aspect gold label. Negative votes can qualify too.
1,308 training texts cover 577/1,216 users. All remaining users and short or
non-English interactions remain in the recommendation graph histories.

## Authorized reserve extension

After requesting this branch submission, the owner requested backup collection.
The [new fixed reserve plan](reserve_collection.md) permits at most 500 additional
profiles / 1,500 additional HTTP attempts; deadline 10 December 18:00 UTC+7.
The retired expanded source remains closed. The new live reserve has independent
state, preserves the inherited source prefix and does not overwrite this handoff.
No model metrics or future-target/text yields control its stopping rule.

Reserve closeout: stopped at **18:26 UTC+7 on 9 December** after 500 additional
profiles / 846 HTTP attempts. The final backup has **1,347 users / 9,782 reviews**,
565 validation / 406 test users and 632 users with eligible opinion training text.
All 19 semantic check groups pass; the original handoff hashes still match.
See [the final reserve report](../reports/data_collection_reserve_20261209.md).
No collector remains running and no additional budget is being opened.

Only one privacy-safe final reserve snapshot should be submitted if needed.
Intermediate snapshots, live state, private HTML/DPAPI and debug output remain
outside the submission. Earlier full_v2 snapshots and bulky inventory/progress
artifacts are omitted from this branch; they remain available on main/history.
The shared team's existing code, pilots and work are retained.

## Human and evaluation decisions still required

The collection owner opens
`%LOCALAPPDATA%/WebMining/private_sampling/team_handoff_human_review_20261209.html`,
checks 20 sources and downloads the completed human CSV. Update only the human
fields in the handoff source_spotcheck_template.csv; keep private HTML off Git.

The evaluation owner reviews source evidence, time assumptions and actual scope,
records a decision, and registers a new evaluation-manifest version for the
original team gate. Existing runners require --pilot-smoke for development until
that registration. Do not edit protected old flags or call smoke results final.
Aspect labels and final matched model comparisons belong to the other team
workstreams. A reserve snapshot also needs acceptance before replacing a benchmark.
