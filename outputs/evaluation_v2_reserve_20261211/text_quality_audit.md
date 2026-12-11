# steam_history_reserve_v1: cleaning and text-quality audit

This audit reports structural and text signals without modifying or removing any source row. Text-pattern counts are screening flags, not proof of spam or inauthentic reviews.

| Check | Value |
| --- | ---: |
| Cohort review rows | 9782 |
| Unique review IDs | 9782 |
| Unique users / games | 1347 / 100 |
| Positive / negative feedback | 9187 / 595 |
| Blank text | 68 |
| Text under 20 tokens | 7540 |
| Median / 90th-percentile token count | 6.0 / 49 |
| Training-time opinion candidates (val) | 1423 (632 users) |
| Refit-time opinion candidates (test) | 1847 (696 users) |
| Repeated user-game pairs | 0 |
| Conflicting feedback pairs | 0 |
| Source/normalized feedback disagreements | 0 |
| Repeated normalized-text groups / excess rows | 279 / 1635 |
| Largest repeated-text group | 152 rows |
| Rows with 'Originally posted by author' marker | 10 |
| Rows with Introduction/Conclusion heading | 11 |
| Rows matching promotional-language signals | 28 |

Detected-language counts: `{"af": 2, "ca": 1, "da": 2, "de": 17, "english": 2147, "es": 6, "fr": 2, "hu": 1, "id": 1, "it": 1, "lt": 1, "nl": 1, "pt": 5, "ru": 10, "sl": 1, "sv": 1, "th": 1, "tl": 1, "tr": 6, "uk": 2, "unknown": 7571, "zh-cn": 2}`.

## Timestamp, edit-status, and opinion breakdown

- Timestamp precision counts: `{"day": 7914, "second": 1868}`
- Edit-time status counts: `{"not_shown_assumed_unedited": 8507, "shown_on_public_page": 1275}`
- Opinion train feedback: `{"negative": 123, "positive": 1300}`
- Opinion refit feedback: `{"negative": 183, "positive": 1664}`

## Cohort funnel

| Stage | Count |
| --- | ---: |
| Seed users discovered | 26701 |
| Profiles attempted | 4133 |
| Discovered in-catalog reviews | 17070 |
| Selected cohort users | 1347 |
| Selected cohort reviews | 9782 |
| Validation target users | 565 |
| Test target users | 406 |
| Opinion candidates (val / test) | 1423 / 1847 |

## Top repeated normalized texts

| Count | Sample (truncated) |
| ---: | --- |
| 152 | `Good` |
| 116 | `Yes` |
| 98 | `Fun` |
| 93 | `Good game` |
| 50 | `nice` |
| 45 | `e` |
| 31 | `GG` |
| 25 | `ye.` |
| 23 | `great game` |
| 22 | `Good Game.` |

## Interpretation

- Repeated review IDs or feedback mismatches are structural errors; this snapshot has none if the corresponding counts are zero.
- Repeated user-game pairs should be inspected before graph construction. Repeated text alone is not a duplicate rule: different users can independently post the same short phrase.
- Short and blank reviews remain valid interaction evidence. They should be omitted from opinion extraction where the registered text-quality rule requires it, not deleted from the graph history.
- Templated-language signals identify records for human source/content review; do not automatically delete or call them fake.
- The separate 20-row public-source/date/content spot-check remains necessary before historical text availability or opinion validity is claimed.
