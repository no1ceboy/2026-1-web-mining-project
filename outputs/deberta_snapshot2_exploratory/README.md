# DeBERTa opinion scores in the recommendation benchmark

This experiment asks whether DeBERTa-based opinion scores improve game recommendations compared with the existing rule-based scores. Both methods supply scores to the same LightGCN recommender. The DeBERTa model detects aspect terms and their sentiment; a fixed project vocabulary maps detected terms to the project's aspect categories. Terms with no unique mapping are excluded from the scores.

## Results

The table reports the mean over three seeds for the same 406 test users. Higher values are better.

| Method | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| LightGCN | 0.3695 | 0.1915 | 0.5468 | 0.2358 |
| LightGCN + rule-based opinions | 0.3752 | 0.1946 | 0.5468 | 0.2376 |
| LightGCN + DeBERTa-based opinions | 0.3530 | 0.1843 | 0.5419 | 0.2318 |

The rule-based pipeline has the highest observed scores, but its NDCG@20 improvement over LightGCN is small: +0.0018, with a paired 95% bootstrap interval of [-0.0018, 0.0055]. The DeBERTa-based pipeline changes NDCG@20 by -0.0040, with an interval of [-0.0086, 0.0003]. Both intervals include zero. They compare each opinion pipeline with LightGCN, not directly with each other. The results do not establish a reliable NDCG@20 improvement.

DeBERTa produced 11,328 positive, negative or neutral terms from 1,847 pre-test reviews. The fixed vocabulary mapped 2,318 terms to exactly one category; 8,982 were unmatched and 28 matched more than one category. This is a mapping constraint, not a measured error rate. The resulting test profiles covered 125 of 406 users and 11,395 of 37,225 eligible user-game pairs. For the other pairs the system used the LightGCN score. The rule-based pipeline covered 166 users and 15,121 pairs.

These are exploratory results: the opinion outputs have not been human-validated, and the test results had been examined during development. The comparison evaluates the full extraction, category mapping and score construction pipeline; it does not isolate the quality of the DeBERTa model itself.

## Experiment details

The evaluation manifest, split manifest, benchmark script, configuration and three seeds (2026, 2027, 2028) match the existing rule-based experiment. The base LightGCN metrics match exactly. Both pipelines select an opinion weight of 0.4 using validation NDCG@20. Profiles use only review text available before the relevant cutoff and exclude target reviews.

The pretrained model is `yangheng/deberta-v3-base-end2end-absa` at revision `23e6d43431a5f96d8a7b7b9721d59bbda30cc63d`. Extraction ran on Kaggle CPU and took 2,804 seconds, excluding model setup and recommendation evaluation. The inference input is the 1,847-review pre-test subset of the larger snapshot. `mapped_train_predictions.jsonl` restricts these predictions to the validation review subset. The `end2end_development_v1` run identifier in mapped records is a legacy label; it does not indicate that only the earlier 50-review sample was processed.

The pinned project commit is `751ae0f38ccc1ae94755882e27ebe546a23cb72c`. [The Kaggle run](https://www.kaggle.com/code/no1ceboy/steam-deberta-snapshot2-cpu) used `kaggle/deberta_full.py`. The extraction summary and predictions are in `extraction/`, the generated profiles and scores in `opinion_profiles/`, and the metrics and per-user results in `ranking/`. The existing rule-based results are in `../evaluation_v2_reserve_20261211/graph_models/opinion_exploratory/`.
