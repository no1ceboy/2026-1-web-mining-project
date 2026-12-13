# Graph coverage

Dataset version **steam_history_reserve_v1**. Split manifest SHA-256 `e209c89b0c8391953f38674414edbd6d7012a903b7fdc2985a58f6463a376d3e`.
Planning gate passed **True**.

| History | Reviews | Observed users | Observed games | Positive users | Positive games | Positive edges | Users with ≥2 positive games | Components | Largest component users | Largest component games | Largest component edges | Eligible target users |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original Steam pilot (reference) | 200 | 199 | 5 | 120 | 5 | 121 | 1 | 4 | 40 | 1 | 40 | — |
| Validation | 7140 | 1347 | 99 | 1347 | 99 | 6846 | 1347 | 1 | 1347 | 99 | 6846 | 565 |
| Test | 8688 | 1347 | 100 | 1347 | 100 | 8234 | 1347 | 1 | 1347 | 100 | 8234 | 406 |

An edge is a distinct positive user–game pair. Components contain incident nodes only.
Validation uses train history. Test refits on history available before the test cutoff.
The original 200-review snapshot is included as a separate coverage reference.
