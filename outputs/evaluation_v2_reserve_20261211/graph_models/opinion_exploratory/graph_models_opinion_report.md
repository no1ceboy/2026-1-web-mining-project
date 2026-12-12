# Snapshot 2 · LightGCN + lexicon opinion

**Exploratory result.** Member 4's score CSVs contain lexicon-derived opinions.
Human reference labels have not been recorded for this extractor. The two
feature cutoffs and input hashes match the shared Snapshot 2 manifest.
The source snapshot still has provisional status pending source review and owner sign-off.

Member 4 score provenance is recorded in opinion_handoff.json.
The evaluator used the shared full candidate sets for all models. The run reproduced
the prior Popularity, PPR, and three LightGCN baselines on both splits.

## All-user results

| Split | Model | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: | ---: |
| validation | LightGCN | 0.3457 ± 0.0097 | 0.1859 ± 0.0064 | 0.5310 ± 0.0134 | 0.2326 ± 0.0034 |
| validation | LightGCN + lexicon opinion | 0.3558 ± 0.0061 | 0.1899 ± 0.0064 | 0.5322 ± 0.0130 | 0.2344 ± 0.0050 |
| test | LightGCN | 0.3695 ± 0.0243 | 0.1915 ± 0.0150 | 0.5468 ± 0.0025 | 0.2358 ± 0.0083 |
| test | LightGCN + lexicon opinion | 0.3752 ± 0.0346 | 0.1946 ± 0.0192 | 0.5468 ± 0.0025 | 0.2376 ± 0.0106 |

Values are mean ± sample standard deviation across matched seeds 2026, 2027, and 2028.
Alpha **0.4** was selected on mean validation NDCG@20 from 0.0 to 0.5
in steps of 0.1. When validation scores tied, the smaller alpha won.
Test used the selected alpha with pre-test refit histories.

- Validation fallback applied to 64.27% of eligible pairs. Opinion coverage was 204/565 users and 18643/52179 pairs.
- Test fallback applied to 59.38% of eligible pairs. Opinion coverage was 166/406 users and 15121/37225 pairs.

On test, the paired all-user NDCG@20 change was **+0.0018**
with a 95% paired user bootstrap interval of
[-0.0018, +0.0055].
The bootstrap resampled users after averaging their matched-seed differences.
On the same 166 covered test users, NDCG@20 moved
from 0.2320 to 0.2364.

## Reproduce

Run scripts/run_member3_benchmark.py with the Snapshot 2 evaluation manifest,
configs/graph_models_reserve_benchmark.json, and an opinion directory containing the
two source score CSVs and opinion_handoff.json. Pass --allow-unvalidated-opinions
for this exploratory run. The metrics JSON records the command and hardware.
