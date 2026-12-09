# Steam Data Collection and Source Evidence

Read [shared coordination](README.md) first. Final handoff: December 10, 18:00.

## Purpose and scope

Provide complete observed review histories for selected users so the group can evaluate personalized recommendations. More isolated reviews per game do not necessarily provide more usable histories.

Own collection settings, resumable runs, collection failures, provenance, and the 20-review source check. Member 2 owns the final evaluation split. Preserve the 100-game catalogue and existing selection rules; do not choose users because they have future positive reviews.

## Inputs

Operational revision, Dec 9: use the [joint completion controller](../collection_orchestration.md)
to require both at least 2,200 users and 20,000 retained reviews. The user count is
now a minimum, and the collected train-eligible prefix may exceed it. This policy
is recorded separately from the unchanged config fingerprint. Its aggregate-volume
stopping limitation and unchanged resource/deadline limits are documented there.
Older snapshots preserve the original behavior described below.

- Active run: configs/steam_history_sampling_full_v2.json, authorized by the collection owner on Dec 8: target 2,200 eligible users and approximately 20,000 reviews, maximum 9,000 profiles and 18,000 HTTP attempts. The stricter planning gate is 1,500 cohort users and 500 eligible users in each holdout. These are planning targets, not completion claims.
- configs/steam_history_sampling_full_v1.json remains the unexecuted original team template (1,000 users, approximately 10,000 reviews; 4,000 profiles/6,000 HTTP attempts). Preserve it and the pilot. The versioned amendment changes seed discovery depth and resource/size targets, not the catalogue or historical cutoffs.
- scripts/steam_history_sampler.py and scripts/build_history_dataset.py.
- docs/sampling_design.md and the existing source-check export tool.
- Existing pilot only as a development reference. Live checkpoints go to outputs/steam_history_full_v2 (ignored by Git); downstream work uses separately named immutable snapshots. See [current status](../data_collection_status.md).

## Start now

1. Confirm access and dependencies from requirements-sampling.txt.
2. Run one batch using the commands below.
3. Read the resulting manifests and stop reason; build the coverage report.
4. Publish a stable snapshot for Member 2, with version, hashes, counts, configuration, and collection times.
5. Continue in bounded batches while Member 2 audits earlier snapshots.

Run from the repository root:

~~~powershell
python scripts/steam_history_sampler.py --config configs/steam_history_sampling_full_v2.json --output-dir outputs/steam_history_full_v2 --max-profiles-per-run 100 --stop-at-utc 2026-12-10T11:00:00Z
python scripts/publish_history_snapshot.py --source outputs/steam_history_full_v2 --destination outputs/NEW_IMMUTABLE_SNAPSHOT
~~~

NEW_IMMUTABLE_SNAPSHOT is a new directory name, never an existing published snapshot. Stop the batch before publishing; the publisher acquires the same exclusive lock and rejects a second writer. It builds proposed views, checks integrity and the shared loader, and records hashes. This does not approve the final split. Do not run four independent crawlers against the same users or output directory.

## Required checks and measurements

After each batch report attempted profiles, complete histories, unavailable/truncated histories, qualifying users, reviews, observed games, positive/negative counts, eligible validation/test users, candidate ranges, eligible English text, request counts, elapsed time, and errors by type.

The old pilot selected 54 eligible users from 100 attempts. Treat this only as an initial reference: later profiles may yield fewer eligible users. Stop at resource limits and respect Retry-After and existing backoff behavior. Keep progress for resumption.

Check 20 source reviews against stored game, vote, date, and text. Record pass/fail/uncertain with reasons. Use approved private lookup tools locally; do not publish raw SteamIDs or private lookup state.

## Data rules

Keep negative, short, and non-English reviews in histories. Record inaccessible and incomplete profiles rather than silently dropping their failure evidence. Do not truncate histories merely to hit an exact review count. Do not combine the per-game quota sample with the history sample.

Do not manually change protected source files or hashes to make validation pass. Correct the collector or publish a documented new version.

## Deliverables and acceptance

- Stable collection snapshot and manifests, source timestamps, request log, and file hashes.
- Completed 20-review source check.
- Concise collection report with actual counts, selection rules, excluded/incomplete profiles, and elapsed time.
- Reproduction/resume command and known access failures.

Member 2 must be able to load the snapshot and explain who was collected and excluded. Missing size targets are reported explicitly. End collection by Dec 10, 18:00; no new rows enter the final evaluation snapshot afterward.

## Report contribution

Write the data acquisition section: source, catalogue, profile selection, request behavior, actual size, failure counts, source verification, and how user histories differ from the original per-game collection.
