# DeBERTa end-to-end opinion extraction — development run

Run on Kaggle against the 50-review development batch on 13 December 2026, using `yangheng/deberta-v3-base-end2end-absa` revision `23e6d43431a5f96d8a7b7b9721d59bbda30cc63d`. The code and protocol are in [the method note](../../docs/end2end_opinion_development.md). The model is not Gemini. It finds aspect terms and sentiment; our existing cue list then maps a detected term to the ten project categories.

## Output and mapping

The model processed 50 reviews in 241 windows. The script retained 217 positive/negative/neutral predicted terms: 71 mapped to exactly one category, 144 had no category match, and two matched more than one category. Unknown-sentiment predictions were skipped and are not included in those counts. These are term counts, not unique reviews or accuracy measurements. The measured 10.32 seconds covers review inference and mapping on a Kaggle GPU, excluding model loading and installation; it is not an estimate for the complete pipeline.

The model detected `balance` as negative and `Rank system` as negative in review 238423549; both map to project categories. It also detected `communication` as negative in that review, but the term was not mapped. The missing category does not necessarily mean the model was wrong: our mapping rule is intentionally narrow. Conversely, an exact term and category match does not guarantee sentiment or context are correct.

## Development diagnostic against an AI draft

Both methods below were compared on the same 50 development reviews with `assistant_development_labels.csv`, an unreviewed AI draft of 102 label rows. A pair means one review and one aspect category; repeated mentions are merged. Overall judgments are scored separately and excluded here.

| Diagnostic | Rule-based | DeBERTa plus cue mapping |
|---|---:|---:|
| Matching review/aspect pairs | 59 | 34 |
| Method-only pairs | 43 | 15 |
| AI-reference-only pairs | 8 | 33 |
| Sentiment match among matched pairs | 33 / 59 (55.9%) | 25 / 34 (73.5%) |

These numbers describe agreement with **one AI draft**, not precision, recall, or accuracy against human truth. The sample is a development set, methods may have been influenced by the same category guide, and the assistant labels may omit or misclassify opinions. The evaluator calls its reference `gold` in JSON field names; in these files that field refers only to the AI draft. Do not use these results to claim a winner or tune against the reserved 200-review evaluation set.

The limited category mapping is the immediate bottleneck: many model terms never reach the project categories, so the observed pair-level comparison cannot separate detection quality from mapping losses. Preserve the raw predictions and review a human-labeled sample with a fixed category mapping before considering a full run or an opinion-augmented recommendation comparison. No model or recommendation improvement is claimed.

Files: `raw_predictions.jsonl`, `mapped_predictions.jsonl`, `summary.json`, `assistant_development_labels.csv`, and the `AI_reference_*_diagnostic.json` outputs. The reserved 200-review batch was not used in this experiment.
