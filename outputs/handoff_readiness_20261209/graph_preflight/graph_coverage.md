# Graph coverage

Dataset version **steam_history_full_v2**. Split manifest SHA-256 `96ccbe7e2b2ffc4cb1a79644fbabafdf0dbeb043af81d18212005edf7ca77e94`.
Planning gate passed **False**.

| History | Reviews | Observed users | Observed games | Positive users | Positive games | Positive edges | Users with ≥2 positive games | Components | Largest component users | Largest component games | Largest component edges | Eligible target users |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Original Steam pilot (reference) | 200 | 199 | 5 | 120 | 5 | 121 | 1 | 4 | 40 | 1 | 40 | — |
| Validation | 6492 | 1216 | 99 | 1216 | 99 | 6213 | 1216 | 1 | 1216 | 99 | 6213 | 513 |
| Test | 7919 | 1216 | 100 | 1216 | 100 | 7486 | 1216 | 1 | 1216 | 100 | 7486 | 366 |

An edge is a distinct positive user–game pair. Components contain incident nodes only.
Validation uses train history. Test refits on history available before the test cutoff.
The original 200-review snapshot is included as a separate coverage reference.
