# steam_history_full_v2: cleaning and text-quality audit

This audit reports structural and text signals without modifying or removing any source row. Text-pattern counts are screening flags, not proof of spam or inauthentic reviews.

| Check | Value |
| --- | ---: |
| Cohort review rows | 4823 |
| Unique review IDs | 4823 |
| Unique users / games | 636 / 100 |
| Positive / negative feedback | 4515 / 308 |
| Blank text | 26 |
| Text under 20 tokens | 3608 |
| Median / 90th-percentile token count | 7 / 52 |
| Training-time opinion candidates | 747 |
| Repeated user-game pairs | 0 |
| Conflicting feedback pairs | 0 |
| Source/normalized feedback disagreements | 0 |
| Repeated normalized-text groups / excess rows | 148 / 705 |
| Largest repeated-text group | 55 rows |
| Rows with 'Originally posted by author' marker | 10 |
| Rows with Introduction/Conclusion heading | 11 |
| Rows matching promotional-language signals | 17 |

Detected-language counts: `{"af": 2, "da": 1, "de": 15, "english": 1156, "es": 1, "fr": 2, "hu": 1, "id": 1, "lt": 1, "nl": 1, "pt": 1, "ru": 8, "tr": 5, "uk": 1, "unknown": 3625, "zh-cn": 2}`.

## Interpretation

- Repeated review IDs or feedback mismatches are structural errors; this snapshot has none if the corresponding counts are zero.
- Repeated user-game pairs should be inspected before graph construction. Repeated text alone is not a duplicate rule: different users can independently post the same short phrase.
- Short and blank reviews remain valid interaction evidence. They should be omitted from opinion extraction where the registered text-quality rule requires it, not deleted from the graph history.
- Templated-language signals identify records for human source/content review; do not automatically delete or call them fake.
- The separate 20-row public-source/date/content spot-check remains necessary before historical text availability or opinion validity is claimed.
