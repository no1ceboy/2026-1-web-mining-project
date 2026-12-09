# Archived: Expanded Joint Completion Controller

**Retired by the owner on 9 December 2026.** The active plan is the
[original team collection guide](final_project/member1_collection.md). Collection
has stopped; do not resume the commands below. Source scope markers block the
retired output directory. This document preserves the earlier implementation and
protocol history, not current requirements.
The later backup request uses [a separate fixed-budget reserve](reserve_collection.md),
not this archived controller or the retired output directory.

# Joint User and Review Completion Controller

Revision authorized on 9 December 2026: continue until a verified immutable snapshot
contains **at least 2,200 complete train-eligible users AND 20,000 retained cohort
reviews**. Counts are minima; whole histories can overshoot them. Raw discovery
rows, incomplete profiles and the older quota sample do not satisfy these goals.

## Protocol revision

The policy `minimum-users-and-retained-reviews-v1` is recorded in new acquisition,
sampling, split and snapshot manifests. The immutable full_v2 config fingerprint,
catalogue, historical windows, discovery order and individual train-eligibility
rules stay unchanged. The user goal becomes a minimum; the builder retains every
eligible complete user in the collected priority prefix instead of capping at
2,200. Earlier snapshots retain their original behavior and hashes.

Aggregate observed review volume now controls the final prefix length. Since that
volume includes later-window history, final sample size is no longer wholly
independent of future-window volume. Report this adaptive stopping limitation.
Individual eligibility and order still use training evidence, and no user needs a
future positive or held-out target. Evaluation targets/scores do not control stopping.

The existing 1,500/500/500 planning gate is reported separately. Collection
completion does not approve the final split, finish source checks, or supply
human aspect labels. Report collection version, completion-policy version, public
export version and split hash together in downstream results.

## Run and resume

The old controller was retired at a saved 1,510-profile / 7,349-row checkpoint.
Before/after source SHA-256 matched
`dfc6fc7e6213b58aca35e5870365537d730ebaa1f5e0b6f67b01ed3e29d9c3b0`.
The new sampler registers the policy with a no-network checkpoint and verifies
that baseline before collecting more profiles. No source observations are edited.

```powershell
.\.venv\Scripts\python.exe scripts/run_history_orchestrator.py --config configs/steam_history_sampling_full_v2.json --output-dir outputs/steam_history_full_v2 --snapshot-root "$env:LOCALAPPDATA/WebMining/history_snapshots/steam_history_full_v2" --stop-at-utc 2026-12-10T11:00:00Z
```

Only one controller may own its lease; a separate lock protects sampler writes
and snapshot copies. Each batch processes at most 100 profiles, freezes a new
snapshot, verifies hashes/privacy/chronology and counts both goals. Resume the
same command after interruption. Already-completed verified data cause no extra
request. Existing snapshots and human CSV labels are preserved.

The process requests Windows idle-sleep prevention and restores its thread state
on exit, without changing the global power plan or keeping the display on.
Explicit user sleep/lid actions still apply. See
[Microsoft SetThreadExecutionState](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate).

## Inspect progress

```powershell
Get-Content outputs/steam_history_full_v2/orchestration_state.json
Get-Content outputs/steam_history_full_v2/collection_progress.json
```

`orchestration_state.json` records status, checked totals, remaining goals, last
snapshot, retry count and stop reason. `collection_complete.json` is written only
after both minima hold in a verified snapshot. Human source/split approval remains
pending. The sampler can report `paused_profile_budget` while verification runs;
use the controller status to assess the whole workflow. All mutable files are in
the Git-ignored live directory; no controller commits or pushes automatically.

For a cooperative stop after the current batch, create
`outputs/steam_history_full_v2/orchestrator_stop.request`; remove only that file
before deliberate resumption. Stopping is not recorded as successful completion.

## Hard limits and failures

The **9,000-profile**, **18,000-HTTP-attempt** limits and **10 December, 18:00 UTC+7**
deadline are unchanged. An earlier stored deadline cannot be extended by resume.
If a limit is reached first, the controller records missing counts and stops
incomplete. It never increases budgets, truncates histories, or fabricates rows.

Transport failures retain bounded request retries plus at most two persisted
controller resumes with 30-second cooldowns. HTTP denials/rate-limit stops are not
bypassed. Integrity/privacy failure aborts publication and records `failed` while
preserving the source and earlier snapshots. Human source checking and final
evaluation-owner approval remain necessary before final benchmark claims.
