# Member 3: graph methods and final recommendation comparison

Read [shared coordination](README.md). Development starts now; final results are due December 11.

## Purpose and scope

Compare a popularity reference, classical graph ranking, learned graph recommendation, and the contribution of review opinions. Keep PPR and LightGCN. Own graph-model configuration, runtime, opinion integration, and comparable results. Member 2 owns the shared evaluator and data decision.

## Inputs

Use src/models/, scripts/run_graph_models.py, configs/graph_models_pilot.json, src/webmining/evaluation.py, outputs/graph_metrics.json, and outputs/opinion_feature_spec_v0.md.

Member 2 provides the dataset, fixed targets/candidates, and hashes. Member 4 provides opinion scores for each prediction cutoff. Until then, use the pilot for development. Synthetic score fixtures can exercise joins but must never appear as experimental opinion results.

## Start now

Run or inspect the existing entry point from repository root:

~~~powershell
python scripts/run_graph_models.py --dataset-dir outputs/steam_history_v3 --config configs/graph_models_pilot.json --output-dir outputs/graph_development --pilot-smoke
~~~

Prepare a distinct final configuration and output directory. The current runner supports popularity, ppr, and lightgcn; opinion combination and per-user prediction export may require implementation. Do not assume those features already exist.

Check new-dataset loading, memory/runtime on the first larger batch, score joins, missing-score handling, and deterministic tie handling. Final measurements require retraining from the frozen dataset, not reuse of a checkpoint fitted to different data.

## Four comparisons

1. Popularity from the shared evaluation implementation.
2. Personalized PageRank.
3. LightGCN.
4. LightGCN with validated opinion scores.

Use three LightGCN seeds, proposed 2026, 2027, and 2028. Match each base run with the same run plus opinions so differences come from the opinion feature. Keep the parameter search small; choose settings on validation only. Record the search budget and selected settings.

The proposed combination is S = (1 - alpha) L + alpha O. L is LightGCN's score normalized to [0,1] within a user's candidates; O is Member 4's opinion score. Search alpha in {0, 0.1, 0.2, 0.3, 0.4, 0.5} using validation only. Missing O falls back to L. Define constant-score normalization and deterministic ties before evaluation. At alpha = 0 the ranking must reproduce plain LightGCN.

## Evaluation and interpretation

Report Recall@10, Recall@20, NDCG@10, and NDCG@20; target-user counts, candidate sizes, and dataset hash; training and ranking time, hardware, configuration, and seeds. Save per-user target ranks.

Report all-user results first. Also compare base and combined LightGCN on the same subset of users with opinion evidence. State the share of candidate pairs that use fallback. Do not compare a covered subset's combined score with the base model's all-user score.

Summarize mean and spread across seeds. With Member 2, calculate paired uncertainty over users for the combined-minus-base difference. Record the uncertainty method and distinguish variation across users from variation across training seeds.

Do not use test scores to select settings or alpha. The old pilot test has already been inspected; document that prior development use rather than claiming it was untouched.

## Acceptance and outputs

Publish configs, exact commands, raw metrics, per-user predictions, runtime, coverage, and a compact comparison table. Verify every method used the same final dataset and evaluator. Explain disagreement across metrics and show a few supported recommendation examples.

A negative opinion-improvement result is valid. If the combined method cannot be completed, identify the integration gap and retain the completed results; do not fabricate a fourth row.

## Report contribution

Explain PPR and LightGCN in plain language, describe the opinion combination and fallback, give the main comparison table, and interpret the result with coverage and uncertainty.
