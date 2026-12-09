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
| Training-time opinion candidates | 1423 |
| Repeated user-game pairs | 0 |
| Conflicting feedback pairs | 0 |
| Source/normalized feedback disagreements | 0 |
| Repeated normalized-text groups / excess rows | 279 / 1635 |
| Largest repeated-text group | 152 rows |
| Rows with 'Originally posted by author' marker | 10 |
| Rows with Introduction/Conclusion heading | 11 |
| Rows matching promotional-language signals | 28 |

Detected-language counts: `{"af": 2, "ca": 1, "da": 2, "de": 17, "english": 2147, "es": 6, "fr": 2, "hu": 1, "id": 1, "it": 1, "lt": 1, "nl": 1, "pt": 5, "ru": 10, "sl": 1, "sv": 1, "th": 1, "tl": 1, "tr": 6, "uk": 2, "unknown": 7571, "zh-cn": 2}`.

## Interpretation

- Repeated review IDs or feedback mismatches are structural errors; this snapshot has none if the corresponding counts are zero.
- Repeated user-game pairs should be inspected before graph construction. Repeated text alone is not a duplicate rule: different users can independently post the same short phrase.
- Short and blank reviews remain valid interaction evidence. They should be omitted from opinion extraction where the registered text-quality rule requires it, not deleted from the graph history.
- Templated-language signals identify records for human source/content review; do not automatically delete or call them fake.
- The separate 20-row public-source/date/content spot-check remains necessary before historical text availability or opinion validity is claimed.
