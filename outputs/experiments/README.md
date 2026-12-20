# Recommendation experiments

The experiments compare collaborative models, aspect features, review-content
features and a linear reranker on a common chronological ranking task. The
primary results and settings are available in:

- [Benchmark results and interpretation](phase3_fusion_and_final/final_benchmark_report.md)
- [Aggregate metrics and paired comparisons](phase3_fusion_and_final/final_metrics.json)
- [Per-user rankings](phase3_fusion_and_final/final_per_user_ranks.json)
- [Selected configuration](phase3_fusion_and_final/locked_config.json)
- [Validation results](phase3_fusion_and_final/validation_report.md)

The validation and test sets contain 565 and 406 eligible users, respectively.
Full and collaborative-only rerankers use the same model family; their
comparison adds aspect and content features together. Feature selection uses
validation folds. Earlier test results were available during development, so
the reported test comparison should be interpreted in that context.

The repository contains the dataset, code and recorded results. Some original
intermediate files, including validation training tensors and candidate-level
tables, are not included. Their absence does not prevent inspection of the
saved metrics and rankings, but a complete rerun requires access to the original
experiment artifacts. The final test runner also checks the saved configuration,
source hashes and scoring marker before executing.
