# Data and results

The main study dataset is in
[`steam_history_reserve_handoff_20261209/`](steam_history_reserve_handoff_20261209/).
It contains the cohort reviews, historical training and refit views, targets,
seen-game masks and data-quality summaries.

The separate review-annotation sample and its records are in
[`annotation_eval_v1/`](annotation_eval_v1/).

The results used in the report are in
[`experiments/phase3_fusion_and_final/`](experiments/phase3_fusion_and_final/):

- `final_metrics.json`: validation and test metrics, paired comparisons and
  feature diagnostics.
- `final_per_user_ranks.json`: recorded ranks for the evaluated users.
- `final_benchmark_report.md`: model comparison and experiment details.
- `locked_config.json`: feature settings and the selected ranking configuration.

Earlier datasets and intermediate experiments remain in this directory to
preserve the history of collection and evaluation. They are not additional rows
to append to the main dataset. The top-level [project README](../README.md)
describes the current task, models and results.
