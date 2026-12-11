# Backup collection closeout — 9 December 2026

The fixed-budget reserve finished at 18:26 UTC+7 on 9 December after processing
500 additional profiles. No collector remains running. It used 846 of the 1,500
additional HTTP attempts: 845 returned HTTP 200 and one transport attempt failed.
The run stopped at its profile ceiling, not a source denial or the deadline.
Of the additional profiles, 486 were complete, 12 page-limited and two unavailable.

| Measurement | Original handoff | Reserve snapshot | Increase |
|---|---:|---:|---:|
| Attempted profiles | 3,633 | 4,133 | 500 |
| Acquisition HTTP attempts | 7,590 | 8,436 | 846 |
| Discovered source rows | 15,299 | 17,070 | 1,771 |
| Eligible cohort users | 1,216 | 1,347 | 131 |
| Retained reviews | 8,907 | 9,782 | 875 |
| Observed games | 100 | 100 | 0 |
| Positive train edges | 6,213 | 6,846 | 633 |
| Validation target users | 513 | 565 | 52 |
| Test target users | 366 | 406 | 40 |
| Eligible opinion training texts | 1,308 | 1,423 | 115 |
| Users with eligible opinion training text | 577 | 632 | 55 |

The new cohort has 9,187 positive and 595 negative reviews. Opinion training
coverage is 632/1,347 (46.9%), compared with 577/1,216 (47.5%); more collected text
has not improved the coverage fraction. Short text still accounts for 77.1%,
with 68 blank reviews. Refit opinion text totals 1,847 reviews from 696 users.
Do not lower eligibility thresholds or remove graph interactions to inflate text
coverage. Annotation and matched model experiments remain the next priorities.

## Published backup and validation

Public copy: `outputs/steam_history_reserve_handoff_20261209/`.
Original immutable snapshot ID: `profiles_04133_requests_08436`.
Its 23 protected file hashes and original snapshot manifest are preserved.
All 19 independently reconstructed semantic check groups passed, and the public
copy passed the identifier/privacy scan. No new ranking metrics were computed.
The publisher also checked both shared-loader splits. New human source-check
outcomes and evaluation-owner acceptance remain pending; the earlier 30 live
source comparisons are evidence for the earlier handoff, not 30 new checks here.

The reserve inherits the original discovery prefix and sampling lineage, with
catalogue, cutoffs, train-defined cohort and text rules unchanged. Only the
extension uses fixed additional-profile/request stopping. It is not a replacement
benchmark approved by the assistant. Keep the 1,216-user handoff unchanged until
the evaluation owner decides which version to register. These snapshots overlap:
never concatenate them or add their user/review counts.

Only this final backup snapshot is submitted on `member1/data-collection`.
Intermediate batch snapshots, live state, temporary tests and private lookup/HTML
remain outside Git. Live data remains in ignored `outputs/steam_history_reserve_v1/`.

## Progress-counter correction

The runner originally reported zero additional source rows because it used the
stale in-memory `record_count` returned by the sampler; the committed manifest
correctly held 17,070. The runner now reloads that manifest after each batch and
reports the normal profile-budget stop explicitly. Local telemetry was corrected
to 1,771 additional rows; no source records or frozen snapshot hashes were changed.
A mock regression check verified the stale-return case without network access
or committing temporary test artifacts.
