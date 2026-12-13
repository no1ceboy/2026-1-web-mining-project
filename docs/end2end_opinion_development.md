# End-to-end aspect extraction: development run

The existing baseline finds aspect cues in a predefined word list, then uses nearby words to infer sentiment. This experiment instead uses `yangheng/deberta-v3-base-end2end-absa` to detect aspect terms and their sentiments together. It is a pretrained token classifier, not a Gemini or other hosted language-model API.

Run the first experiment only on the 50 existing development reviews. Do not tune the implementation using the reserved 200-review evaluation batch. Those development labels are AI drafts, so comparisons with them are diagnostic agreement, not measured human accuracy.

The model returns aspect terms, not the project's ten categories. `scripts/opinion_end2end.py` preserves positive, negative, and neutral predicted terms and their offsets and category matches. It emits a mapped record only when exactly one existing category's cue matches the predicted term. Unmapped and ambiguous terms remain in raw output. The model's `Unknown` sentiment predictions are currently skipped, so the raw count is not a count of every model prediction. The category mapping still depends on the current cue list: the experiment does not claim the entire category pipeline is free of keywords.

Reviews are split into clauses and token windows of at most 240 tokens. Each window retains its original character offset; the model can miss context at window boundaries. Its predicted term is the exact text at the model offsets. The mapped record's evidence is the surrounding window, not a validated opinion span. The model's published label set does not directly support mixed sentiment or overall game judgments. These cases require separate evaluation.

## Run

Requires PyTorch, `transformers`, `sentencepiece`, and model access. Start on a GPU if available, or select CPU. Model weights are downloaded from the model provider.

```text
python scripts/opinion_end2end.py --output-dir outputs/end2end_development --max-reviews 50
```

The script uses `outputs/annotation_batch_v0.csv` to select reviews from `outputs/steam_pilot.jsonl`. Output contains raw predictions, single-category mapped predictions, and a summary with counts, model revision when available, input hashes, device, and elapsed time. Inspect unmapped and ambiguous terms before considering a broader run. Do not create an opinion-feature or ranking claim without checking historical cutoffs and obtaining appropriate independent reference labels.

Model source: <https://huggingface.co/yangheng/deberta-v3-base-end2end-absa>.

## Snapshot 2 exploratory ranking run

`kaggle/deberta_full.py` pins the project implementation commit and submits a single GPU extraction for the test-cutoff text. The script checks that all validation-cutoff review IDs and text are present unchanged in that input, filters the resulting predictions to validation IDs, and builds the two opinion profiles separately through the existing cutoff and target-exclusion rules. It then runs the existing matched-seed evaluation, choosing the opinion weight on validation only. Scores are marked `human_validated: false` and require the runner's explicit exploratory flag. Model and mapping choices follow a development experiment and earlier test results were already viewed; any new test comparison is exploratory.

The category mapping remains the fixed development version. The first full run does not establish a better mapping, a validated extractor, or a causal opinion benefit. Preserve its category coverage and uncertainty alongside all ranking metrics.
