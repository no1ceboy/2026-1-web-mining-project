# Steam Collection: Status and Instruction Review

Review date: 9 December 2026, Asia/Ho_Chi_Minh (UTC+7).
Scope: data collection, sampling, source evidence, and downstream data interfaces.

## Active decision: original team plan, collection stopped

The owner restored the original team plan on 9 December. The expanded joint-goal
controller stopped cooperatively at a saved batch boundary at 14:12 UTC+7. No
collector remains running. The retired source directory has a durable scope
marker preventing accidental resumption of the expansion.

| Requirement | Current handoff | Original team plan |
|---|---:|---:|
| Eligible users | 1,216 | Aim 1,000; minimum gate 500 |
| Retained reviews | 8,907 | Approximately 10,000, soft target |
| Observed games | 100 | Catalogue of 100 |
| Validation / test users | 513 / 366 | At least 100 / 100 |
| Candidate range | 72–97 | More than 20 |
| Automated integrity | PASS | Required alongside human checks |
| Human source check / final split approval | Pending / Pending | Required for final handoff |

The [team handoff](../outputs/steam_history_team_handoff_20261209/) preserves its
original snapshot ID, hashes and full_v2/joint-policy provenance. It was collected
under the previously authorized expansion (3,633 profiles, 7,590 requests); this
exceeds the original 6,000-request template and is explicitly disclosed. It is not
reclassified as a literal full_v1 crawl. The original numerical gate passes in
[a separate closeout review](../outputs/repository_audit/team_plan_closeout.json);
protected source manifests keep their original stricter planning-gate result.

Next steps are the 20-review human source check and evaluation-owner freeze, not
further collection toward 20,000 rows. The new
[active plan](../configs/active_collection_plan.json) supersedes the expansion.
All prior snapshots and their hashes remain unchanged.

Technical closeout: all 19 independently reconstructed semantic check groups
passed, including source fidelity, cohort, time masks and targets. Thirty current
public-source comparisons passed (20 original samples plus ten diagnostic risk
cases). No human outcomes were fabricated. See the
[handoff explanation and adequacy assessment](team_handoff_explained_vi.md),
[acquisition report](../reports/data_acquisition_team_handoff.md) and
[readiness package](../outputs/handoff_readiness_20261209/README.md).
The private human form is
`%LOCALAPPDATA%/WebMining/private_sampling/team_handoff_human_review_20261209.html`.
The freeze proposal is prepared; evaluation-owner acceptance and registration
of an approved evaluation-manifest version are still pending.

## Historical implementation and earlier checkpoints

Everything below is historical context. Statements about a running controller,
continuing batches or older source-check sheets are superseded by the active
decision above; none of the reference commands authorizes renewed collection.

## Retired controller revision: 9 December

The owner requested joint user/review completion. The [new controller](collection_orchestration.md)
is active under policy `minimum-users-and-retained-reviews-v1`: collect until a
verified snapshot has at least 2,200 train-eligible users AND 20,000 retained
reviews, subject to unchanged profile/request/deadline limits. The user count is
now a minimum rather than an export cap. The aggregate-volume stopping limitation
is explicitly recorded; prior snapshots preserve the earlier soft review target.

Its [verified baseline](../outputs/steam_history_full_v2_joint_v1_profiles_01510/)
contains 636 users, 4,823 reviews, 263 validation and 189 test users. Source handoff
preserved all 7,349 observation rows byte-for-byte. The controller has resumed the
next batch; current checked counts and remaining minima are recorded in
`outputs/steam_history_full_v2/orchestration_state.json`. See
[activation evidence](../outputs/repository_audit/orchestration_activation.json).
Source checking and evaluation-owner approval remain pending.

## Latest verified handoff: 9 December, 07:43 UTC+7

The collector is continuing within the registered 100-profile batch limit. The
latest checked snapshot is [910-profile public export](../outputs/steam_history_full_v2_public_v1_profiles_00910/),
original immutable snapshot ID `profiles_00910_requests_02560`. This is an unchanged copy of
the local verified snapshot; its hashes and original build provenance are retained.
Live acquisition can be ahead of the frozen numbers below.

| Measurement | Checked snapshot | Registered full_v2 target |
|---|---:|---:|
| Attempted profiles | 910 | 9,000 maximum |
| Complete / truncated / unavailable | 835 / 58 / 17 | Report all outcomes |
| Source reviews discovered | 5121 | No row quota |
| Selected users | 472 | 2,200; minimum size gate 1,500 |
| Selected review rows | 3717 | Approximately 20,000, soft target |
| Observed games | 100 | Fixed catalogue of 100 |
| Positive / negative reviews | 3465 / 252 | Retain both |
| Train positive edges / warm games | 2,550 / 99 | Report actual coverage |
| Median positive training games per user | 4 | At least 3 for membership |
| Train graph components | 1 | Connectivity alone is not an evaluation gate |
| Validation / test users | 198 / 140 | At least 500 / 500 |
| Validation / test candidate ranges | 77?96 / 75?97 | More than 20 |
| English opinion text: train / refit | 600 / 845 | Separate cutoff-specific views |
| Users with eligible train opinion text | 246 / 472 (52.1%) | Report fallback coverage |
| Reviews under 20 tokens | 2,714 / 3,717 (73.0%) | Keep interactions; flag text |
| Blank text | 17 | Keep interactions; flag text |
| HTTP attempts at snapshot | 2,560 | 18,000 maximum |
| Automated integrity / registered size gate | PASS / FAIL | Human checks remain separate |

### Assessment and measured yield

This is a useful larger development snapshot for the common evaluator, PPR,
LightGCN and opinion extraction. The graph contains real multi-game histories and
all 100 catalogue games are observed. No duplicate review IDs, repeated user-game
pairs or feedback-mapping conflicts were found. Candidate counts exceed 20.
The results describe the registered active-reviewer cohort, not all Steam users.

The larger planning gate is still unmet: user count is 21.5% of the 2,200 target;
retained reviews are 18.6% of the approximate 20,000 target. Holdout coverage is
39.6% / 28.0% of the 500/500 targets. With one target per user, one user changes
Recall by about 0.51 / 0.71 percentage points. Larger exploratory experiments can
start, but no final split approval or claim of model superiority is implied.

Yield has fallen as expected from train-evidence priority. The 110-to-510-profile
batches added 64, 67, 64 and 67 eligible users per 100 profiles. The last three
batches added 24, 28 and 27. The most recent 100 profiles added 180 retained
reviews and 8 test users. Do not extrapolate the early 85%-yield batch. At the
observed cumulative 7.88 reviews/user, 2,200 users would imply about 17,300 reviews,
and later yield may be lower still. The 20,000 count is a soft planning goal;
never force it by truncation, changing dates, or selecting future-positive users.

Opinion text remains the main quality limitation: 73% is short and 47.9% of users
have no eligible training text. The 600 training texts permit annotation and
extractor development; they are not 600 gold labels. There are 116 repeated
normalized-text groups with 518 excess occurrences, plus 17 blank texts. These
are screening flags, not proof of spam or instructions to delete graph evidence.
Negative recommendations total 252; complaint analysis must report denominators
and class support. Human source checks and independent aspect/sentiment labels
are still required.

### Runtime interruption and remaining work

Request timestamps have a gap of about 7 hours between 00:38:36 and 07:39:53 local
time. Windows recorded a sleep event at the beginning of that gap. The request
log alone cannot establish the precise duration/cause of every suspended interval;
collection is now making fresh requests. Earlier active-crawl time projections
must not be treated as elapsed wall-clock promises. Keep the collection machine
awake and connected; no system power settings were changed by this review.

Continue without changing the catalogue, historical windows, selection rules,
9,000-profile/18,000-attempt ceilings, or **10 December, 18:00 UTC+7** stop deadline.
Review actual final yield and report unmet targets rather than silently extending
the budget. The evaluation owner approves the final split before final model
comparison. No new ranking metrics or human-validated accuracy scores were generated.

Current source-check CSV: [20-review sheet](../outputs/steam_history_full_v2_public_v1_profiles_00910/source_spotcheck_template.csv).
Its private HTML is `%LOCALAPPDATA%/WebMining/private_sampling/steam_history_full_v2_profiles_00910_requests_02560_spotcheck.html`.
Earlier completed checks can be referenced by review ID and text version; do not
fill every per-batch sheet or overwrite existing human work. All source text
redactions are versioned and preserve the encrypted original; see
[privacy policy](public_data_privacy.md).

## Earlier status record: 21:40–21:46 on 8 December

The collection workstream is **not complete**. The collector and automated checks
are implemented, and a first partial snapshot is available. The larger acquisition,
20-review human source check, and evaluation-owner approval are still open.

The fixed seed-discovery pass covered all 100 catalogue games: 29,699 seed records
examined, 2,266 excluded by the historical eligibility checks, and 26,701 distinct
hashed reviewer candidates. These are candidates, not retained cohort users.

### Published partial handoff

Snapshot: [steam_history_full_v2_batch_00010](../outputs/steam_history_full_v2_batch_00010/).
Frozen at **21:40 on 8 December** (14:40 UTC). It preserves the stopped checkpoint;
later collection does not append to this snapshot.

| Measurement | Observed |
|---|---:|
| Profiles attempted | 10 |
| Complete / page-limited / in progress | 6 / 3 / 1 |
| Raw in-catalogue reviews | 91 |
| Retained cohort users / reviews | 6 / 78 |
| Observed cohort games / catalogue games | 48 / 100 |
| Positive / negative cohort reviews | 75 / 3 |
| Positive training edges / warm training games | 58 / 36 |
| Median positive training games per selected user | 8.5 |
| Eligible validation / test users | 0 / 2 |
| Test candidate count range | 31–33 |
| English opinion texts: validation / test inputs | 12 / 30 |
| HTTP attempts: successes / failures | 346: 336 / 10 |
| Automated integrity / planning gate | PASS / FAIL |
| Human source verification / final split approval | Pending / Pending |

The collection interval recorded in this checkpoint is 20:59:59–21:39:31 local
time, about 39.5 minutes including the seed pass and interrupted execution. The
source stop occurred after bounded network retries, not after exhausting the
18,000-request allowance. The subsequent resume exposed DNS resolution and
connection-reset failures. Neither is evidence that collection has finished.

Acquisition state at **21:46:32 on Dec 8**: still 10 attempted profiles and
91 raw reviews; 355 HTTP attempts in total. The local runner exhausted its two
additional transport-failure resumes and exited. No collector remained running at that check.
Check normal Steam Community connectivity before resuming. The failure state and
request evidence are preserved; do not claim collection is progressing while it
is paused. See [machine-readable checkpoint](../outputs/repository_audit/collection_checkpoint.json).

The [21:46 immutable handoff](../outputs/steam_history_full_v2_checkpoint_20261208/)
was rebuilt from this final stopped state using committed snapshot tooling at
`b8451d0`. It includes all 355 request events and the final deadline/failure state.
Its raw and derived review rows are identical to the earlier handoff; it adds no
users or reviews. The earlier snapshot is preserved, and the two must not be merged.
See [current snapshot provenance](../outputs/steam_history_full_v2_checkpoint_20261208/snapshot_manifest.json).

The partial snapshot is an early handoff for loader/interface development. It
does not replace the 54-user v3 pilot or establish final ranking performance.
See [sampling audit](../outputs/steam_history_full_v2_batch_00010/sampling_audit.json),
[integrity report](../outputs/steam_history_full_v2_batch_00010/verification_report.md),
and [snapshot hashes](../outputs/steam_history_full_v2_batch_00010/snapshot_manifest.json).
The snapshot manifest records raw code-file hashes from the local build environment;
source-code line endings can differ across checkouts. Dataset JSON/JSONL hashes
are byte-preserved by .gitattributes.

## Branch and file coverage

Fetched all origin refs and inspected every tracked file at the following branch
tips. All listed tips are ancestors of `origin/main` at `c25b499`; no additional
unmerged work was found at these tips. The workspace was fast-forwarded from
`54cef61` to `c25b499`, preserving the uncommitted collection implementation.

| Ref | Reviewed head | Tracked files |
|---|---|---:|
| Local feat/steam-data-collection | a09fba6 | 8 |
| Local main | c25b499 | 128 |
| origin/main | c25b499 | 128 |
| origin/codex/final-project-plan | 5dd00e3 | 128 |
| origin/codex/progress-report | 4d56573 | 122 |
| origin/member2/data-evaluation | 9f09c8d | 85 |
| origin/member3/graph-models | 9346c05 | 95 |
| origin/member4/opinion-mining | b7dda4d | 100 |

There are **147 distinct blobs, 15,536,698 bytes** across these refs. Identical
files shared by branches were read once. The [file inventory](../outputs/repository_audit/branch_files.json)
records every path, ref, blob ID, SHA-256 and inspection method. UTF-8 text was read
fully; every JSON/JSONL/CSV record was parsed; Python files were parsed as ASTs;
both PDF pages were text-extracted. Collection instructions, sampling code, the
common loader, graph inputs, and opinion availability/join interfaces were reviewed
for handoff compatibility. Format parsing does not constitute validation of all
model algorithms or experimental claims. No AGENTS.md was found in these refs
or the applicable workspace ancestor directories.

The newly generated full_v2 snapshot is separate from this branch-tip inventory;
its complete rows and manifests were checked by the snapshot verifier and shared
loader. The current working-tree changes are covered by the unit suite and recorded
in the integration commit, rather than being described as pre-existing branch work.

## Applicable instructions and reconciled changes

The current assignments are the [final-project coordination guide](final_project/README.md)
and [collection guide](final_project/member1_collection.md). README explicitly makes
these newer assignments authoritative over the older checkpoint guides. The
[evaluation contract](evaluation_contract.md) controls shared IDs, history files,
seen-game masks and candidates. Older branch plans mentioning a demo, Amazon
fallback, or November milestones are historical context; the December plan does
not require an extra application, model family, or source.

| Requirement | Current implementation / outstanding evidence |
|---|---|
| Larger sample authorized by collection owner | New full_v2 config: 2,200 users, approximately 20,000 whole-history reviews; 9,000-profile/18,000-attempt ceilings. Original full_v1 remains unchanged. |
| Keep catalogue, cohort rule and cutoffs fixed | Same 100-game frame, at least three positive training games, 2024/2025 cutoffs; up to three historical seed pages/game. No selection on future targets. |
| Bounded batches and one writer | At most 100 processed profiles/run; OS-exclusive output lock; request budget persists across retries and resumes. |
| Immutable handoff | Publisher copies a stopped checkpoint under the collector lock; refuses an existing destination; builds/checks a new snapshot before publishing. |
| Preserve source evidence | Raw reviews, seed manifest, request log, status/exclusions, source timestamps, metadata and hashes retained. Incomplete histories excluded with evidence. |
| Preserve negative, short and multilingual interactions | Retained; English/length restrictions affect opinion inputs only. Quota sample remains separate. |
| Historical text access | Training/refit views mask unavailable text. Separate opinion exports exist for each cutoff; exact seed interaction times do not unlock later public text. |
| Downstream compatibility | Shared loader accepts the snapshot. Quality audit now accepts an explicit dataset path and reports its actual version. Opinion profiles accept the snapshot path and use text availability bounds. |
| Final split authority | Proposed status retained; the evaluation owner must audit and approve the final split. No final model comparison was run on this checkpoint. |
| Human source evidence | Twenty rows exported, including game/vote/date/text outcome fields. Human labels are blank. Automated integrity is not human verification. |
| Collection stop | Deadline 10 December, 18:00 UTC+7 = 11:00 UTC. New requests stop before the deadline; no automatic budget extension. |
| Integration | Direct main integration follows the collection owner's earlier explicit authorization. Other workstream changes were retained. |

Two interface defects were corrected during review: the quality audit labeled any
input as v3, and opinion-profile construction read pilot manifests regardless of
the supplied review path. Opinion availability now also honors the separate text
bound instead of relying solely on the interaction bound. Existing pilot data,
annotations, model outputs, and their hashes were not regenerated.

Integration validation: 51 unit tests passed, including crash/resume, writer locking,
cursor replay, repeated-page rejection, deadline enforcement, historical text
masking, candidate tampering and immutable publication. The new partial snapshot
passed independent hash/privacy/temporal checks and both shared-loader splits.

## Continue and inspect

The live directory `outputs/steam_history_full_v2/` is ignored by Git and must not
be used directly by model readers. Stop a batch before publishing a new snapshot.
An existing local collector owns its lock; do not launch another sampler beside it.

```powershell
.\.venv\Scripts\python.exe scripts/steam_history_sampler.py --config configs/steam_history_sampling_full_v2.json --output-dir outputs/steam_history_full_v2 --max-profiles-per-run 100 --stop-at-utc 2026-12-10T11:00:00Z
.\.venv\Scripts\python.exe scripts/publish_history_snapshot.py --source outputs/steam_history_full_v2 --destination outputs/NEW_IMMUTABLE_SNAPSHOT
```

The optional local batch runner waits for the existing writer, continues bounded
batches, and publishes/checks each stopped batch outside Git. It does not commit
or push automatically. It permits at most two additional resumes for transport
failures with a 30-second cooldown; it does not automatically resume HTTP denials,
rate limits, parse/integrity failures, budget limits or the deadline.

```powershell
.\.venv\Scripts\python.exe scripts/run_history_batches.py --config configs/steam_history_sampling_full_v2.json --output-dir outputs/steam_history_full_v2 --snapshot-root "$env:LOCALAPPDATA/WebMining/history_snapshots/steam_history_full_v2" --stop-at-utc 2026-12-10T11:00:00Z
Get-Content outputs/steam_history_full_v2/sampling_manifest.json
Get-Content outputs/steam_history_full_v2/collection_progress.json
```

The progress file identifies the latest successfully checked local snapshot;
the sampling manifest is the current acquisition state. Source failure is a
reported stop, never a completion flag. Once a useful larger checkpoint exists,
publish it under a new repository snapshot name for the evaluation owner.

## Human work still required

Open `%LOCALAPPDATA%/WebMining/private_sampling/steam_history_full_v2_batch_00010_spotcheck.html`
on the collection machine. For the 20 sampled reviews, compare game, recommendation
vote, creation/edit date and text with the public source. Fill pass/fail/uncertain
with reasons in [the public CSV](../outputs/steam_history_full_v2_batch_00010/source_spotcheck_template.csv),
and record language, meaningfulness and evidence fidelity. Do not upload the private
HTML or DPAPI state. Source checks do not replace the separate human aspect-labeling
assignment coordinated by the opinion-mining owner.

The latest checkpoint also has its own private HTML named
`steam_history_full_v2_checkpoint_20261208_spotcheck.html` and a
[source-check CSV](../outputs/steam_history_full_v2_checkpoint_20261208/source_spotcheck_template.csv).
The 20 sampled review IDs are identical, so completed checks on the earlier sheet
can be referenced with their provenance; do not repeat or invent human labels.

The collector can continue independently while these checks are performed. Final
handoff still requires sufficient measured coverage (or an explicit limitation),
completed source checks, and evaluation-owner approval before final model tuning.
