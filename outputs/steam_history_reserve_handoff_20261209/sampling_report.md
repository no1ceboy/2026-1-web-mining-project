# User-history sampling audit

Version: `steam_history_reserve_v1`. Generated 2026-12-09T11:26:48.298512Z.

Collection status: **profile_frame_exhausted_or_user_cap**. Planning gate passed: **True**.

This report evaluates a new acquisition strategy, not a claim that filtering single-review users fixes the original population. The target population is explicitly a train-defined active-reviewer cohort.

| Check | Value |
| --- | ---: |
| Seed users discovered using pre-cutoff API records | 26701 |
| Profiles attempted | 4133 |
| Raw in-catalog reviews discovered | 17070 |
| Users with discovered in-catalog reviews, before cohort filtering | 4055 |
| Selected users (>=3 positive training games) | 1347 |
| Selected review records | 9782 |
| Observed games in selected cohort | 100 |
| Fixed catalogue games | 100 |
| Positive reviews | 9187 |
| Negative reviews | 595 |
| Blank texts retained as interactions | 68 |
| Short texts flagged separately | 7540 |
| English text candidates available before training cutoff | 1423 |

## Distribution before filtering the cohort

Do not present the selected cohort's minimum degree as an improvement in the whole Steam population. The following includes every user with an observed in-catalog review, including incomplete profiles.

| Distinct positive games observed | Users |
| --- | ---: |
| 0 | 3 |
| 1 | 1184 |
| 2 | 787 |
| 3 | 517 |
| 4 | 377 |
| 5 | 253 |
| 6 | 238 |
| 7 | 146 |
| 8 | 111 |
| 9 | 87 |
| 10 | 70 |
| 11 | 56 |
| 12 | 57 |
| 13 | 36 |
| 14 | 36 |
| 15 | 20 |
| 16 | 21 |
| 17 | 14 |
| 18 | 9 |
| 19 | 12 |
| 20 | 5 |
| 21 | 4 |
| 22 | 1 |
| 23 | 2 |
| 25 | 5 |
| 26 | 1 |
| 28 | 1 |
| 29 | 1 |
| 33 | 1 |

## Chronological coverage

| Check | Validation | Test |
| --- | ---: | ---: |
| Historical positive edges | 6846 | 8234 |
| Warm items | 99 | 100 |
| Eligible target users | 565 | 406 |
| Targets with >20 candidates | 565 | 406 |
| Candidate count, min..max | 72..96 | 72..97 |

The windows are proposed coverage diagnostics, not Recall/NDCG results. A user is never required to have a future target to enter the training cohort. Evaluation eligibility is subsequently reported per window.

## Acquisition versus filtering

- Profile statuses: `{'complete': 3960, 'truncated_page_limit': 121, 'unavailable': 52}`.
- Cohort exclusions: `{'profile_not_complete': 95, 'insufficient_training_positive_games': 2613}`.
- Matched positive users in the old snapshot and complete new profiles: 3. Observed positive edges for those matched users: old 3, new 34.
- This matched comparison has a different discovery window and source method. It measures additional observed history for shared users, not a causal or representative population comparison.

## Limits and next actions

- Do not report 10000 new cohort reviews or 100 observed cohort games unless the table actually reaches those counts. The 100-game catalogue is a frame, not a quota that is forcibly filled.
- Fixed-budget reserve: retain all train-eligible users in the collected prefix. Stop on additional profile/request ceilings or deadline, never text yield, targets or ranking scores. This extension includes its parent's original sampling lineage.
- Incomplete/private/parse-failed profiles are excluded from the cohort and counted; this introduces public-profile/nonresponse bias. Public pages can shift during collection and are not immutable snapshots.
- Public dates have day precision and an unknown timezone. The +38h bound is conservative for UTC offsets within +/-14h, conditional on the displayed date being correct. Missing edit dates are assumed unedited by the UI, not guaranteed by an API; manually validate a spot sample before final historical claims.
- Matching seed interactions are anchored to exact API times when review ID, app, label and displayed date bounds agree. This does not assign exact times to other records or relax the public text availability bound.
- Keep multilingual/short/blank review interactions; English detection and a minimum 20-token rule affect the opinion-training view only. Detector scores are not calibrated accuracy, and these flags do not validate aspect extraction or remove all memes.
- Popularity means positive count in this conditional cohort. Quota-free cohort acquisition does not estimate full-platform popularity, and no inverse-probability weighting is claimed.
- This config targets 1000 cohort users and approximately 10000 reviews. The evaluation planning gate requires at least 500 cohort users and 100/100 eligible validation/test users with >20 candidates. If unmet, report the failure, resume within the registered budget or reconsider the source; never choose a different split based on ranking metrics.
- Coordinate split/loader contracts with the evaluation owner. These files are sampling/coverage evidence; no recommendation models or gold human annotations were fabricated.
