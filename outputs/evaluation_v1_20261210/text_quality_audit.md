# steam_history_full_v2: cleaning and text-quality audit

This audit reports structural and text signals without modifying or removing any source row. Text-pattern counts are screening flags, not proof of spam or inauthentic reviews.

| Check | Value |
| --- | ---: |
| Cohort review rows | 8907 |
| Unique review IDs | 8907 |
| Unique users / games | 1216 / 100 |
| Positive / negative feedback | 8344 / 563 |
| Blank text | 48 |
| Text under 20 tokens | 6849 |
| Median / 90th-percentile token count | 6 / 49 |
| Training-time opinion candidates (val) | 1308 (577 users) |
| Refit-time opinion candidates (test) | 1704 (636 users) |
| Repeated user-game pairs | 0 |
| Conflicting feedback pairs | 0 |
| Source/normalized feedback disagreements | 0 |
| Repeated normalized-text groups / excess rows | 258 / 1418 |
| Largest repeated-text group | 127 rows |
| Rows with 'Originally posted by author' marker | 10 |
| Rows with Introduction/Conclusion heading | 11 |
| Rows matching promotional-language signals | 27 |

Detected-language counts: `{"af": 2, "ca": 1, "da": 2, "de": 17, "english": 1968, "es": 5, "fr": 2, "hu": 1, "id": 1, "lt": 1, "nl": 1, "pt": 5, "ru": 10, "sl": 1, "sv": 1, "th": 1, "tl": 1, "tr": 5, "uk": 2, "unknown": 6878, "zh-cn": 2}`.

## Timestamp, edit-status, and opinion breakdown

- Timestamp precision counts: `{"day": 7170, "second": 1737}`
- Edit-time status counts: `{"not_shown_assumed_unedited": 7722, "shown_on_public_page": 1185}`
- Opinion train feedback: `{"negative": 116, "positive": 1192}`
- Opinion refit feedback: `{"negative": 174, "positive": 1530}`

## Cohort funnel

| Stage | Count |
| --- | ---: |
| Seed users discovered | 26701 |
| Profiles attempted | 3633 |
| Discovered in-catalog reviews | 15299 |
| Selected cohort users | 1216 |
| Selected cohort reviews | 8907 |
| Validation target users | 513 |
| Test target users | 366 |
| Opinion candidates (val / test) | 1308 / 1704 |

## Top repeated normalized texts

| Count | Sample (truncated) |
| ---: | --- |
| 127 | `Good` |
| 103 | `Yes` |
| 90 | `Fun` |
| 79 | `Good game` |
| 48 | `nice` |
| 40 | `e` |
| 25 | `ye.` |
| 22 | `great game` |
| 20 | `very good` |
| 19 | `I will leave the cat here, so that everybody who passes by can pet it and give it a thumbs up and awards ／＞ フ \| _ _ l ／`` |

## Interpretation

- Repeated review IDs or feedback mismatches are structural errors; this snapshot has none if the corresponding counts are zero.
- Repeated user-game pairs should be inspected before graph construction. Repeated text alone is not a duplicate rule: different users can independently post the same short phrase.
- Short and blank reviews remain valid interaction evidence. They should be omitted from opinion extraction where the registered text-quality rule requires it, not deleted from the graph history.
- Templated-language signals identify records for human source/content review; do not automatically delete or call them fake.
- The separate 20-row public-source/date/content spot-check remains necessary before historical text availability or opinion validity is claimed.
