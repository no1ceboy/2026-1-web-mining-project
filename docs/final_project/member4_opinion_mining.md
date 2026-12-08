# Member 4: opinion extraction, validation, and complaint analysis

Read [shared coordination](README.md). Reference labels are due December 10; final analysis and scores are due December 11.

## Purpose and scope

Identify which game aspects reviews discuss and whether each aspect is praised or criticized. Establish extraction accuracy with human labels, then provide opinion features for recommendation. Own the category guide, annotation process, extraction comparison, aspect summaries, and opinion-score export.

Steam's overall positive/negative vote is separate from sentiment about individual aspects. A positive review may criticize performance; a negative review may praise the story.

## Inputs and current state

Start with outputs/aspect_guide_v0.md, outputs/annotation_batch_v0.csv, outputs/opinion_validation_v0.md, outputs/opinion_feature_spec_v0.md, and scripts/opinion_*.py. The 50-review development batch exists, but the human reference-label file is empty in the recorded repository. A machine-generated draft exists and is not ground truth.

Two extraction modes exist: lexicon and hf-absa. Both use the same cue list for finding aspects; the pretrained model changes sentiment classification. It is not an independent end-to-end aspect detector.

## Start now

1. Finish the guide with definitions, positive/negative/neutral/mixed examples, no-aspect rules, and evidence spans.
2. Complete the 50 development labels; have another member independently label the 15 shared examples.
3. Run both extractors on development data and inspect ambiguity, negation, sarcasm, and missed aspect cues.
4. Reserve approximately 200 separate reviews for evaluation, spanning games, votes, and text lengths. Include reviews without detected cues. Record selection rules and any overlap with other samples.
5. Assign about 50 primary reviews per member and 40–50 independently double-labeled reviews in total. Resolve disagreements after independent labeling.

Do not expose independent annotators to each other's labels or model suggestions. Save annotator IDs, original labels, and adjudicated labels. Tune rules/model choices on development evidence; reserve final evaluation labels for measuring quality.

## Running extraction

Inspect command help and use explicit input/output paths. For example:

~~~powershell
python scripts/opinion_extract.py --input PATH_TO_REVIEWS --output PATH_TO_EXTRACTIONS --backend lexicon --max-reviews N
python scripts/opinion_extract.py --input PATH_TO_REVIEWS --output PATH_TO_EXTRACTIONS --backend hf-absa --max-reviews N
~~~

PATH_TO_REVIEWS, PATH_TO_EXTRACTIONS, and N are placeholders. The default max-reviews is 500; set it deliberately and verify processed counts so the larger collection is not silently truncated. Record model version, cue list, batch size, device, elapsed time, and input hash. Use Kaggle if local pretrained inference is impractical; measure a small batch before estimating total runtime.

## Quality metrics

Use scripts/opinion_evaluate.py with explicit source, annotations, extraction, eval-ids, metrics, and disagreements paths. Report aspect detection precision/recall/F1, aspect-and-sentiment performance, sentiment accuracy on matched aspects, evidence-span quality, and per-category support. Report independent annotation agreement. Define averaging and matching rules so numbers are interpretable.

A model-output count is not an accuracy measurement. Avoid selecting only reviews the extractor can already parse.

## Opinion-score handoff

Use Member 2's separate historical text exports for validation and test. Build user/game profiles only from text permitted before each prediction date. Preserve ID types. Supply user_id, item_id, split, O, coverage/missing status, input hashes, and profile settings.

The existing profile script accepts explicit reviews, extraction, catalogue-reviews, and out-dir arguments; inspect its remaining pilot assumptions before final use. Missing opinion evidence must remain missing, not silently become a zero preference.

Follow the proposed score definition in outputs/opinion_feature_spec_v0.md and agree with Member 3 on normalization, null handling, and joins. Report covered users, games, candidate pairs, and review support. Aspect mention frequency is a proposed indicator of interest; it does not prove preference.

## Complaint findings and acceptance

Report which aspects are criticized among negative recommendations, with counts and denominators, exact supporting review spans, and representative extraction errors. Count reviews rather than repeated phrase hits when describing review prevalence. If negatives were oversampled for annotation, do not present unweighted annotation proportions as population estimates.

Deliver the labels and selection manifest, extractor configurations, reserved evaluation metrics, error examples, opinion scores for both dates, coverage report, and reproducible commands. Member 3 must be able to join the outputs using the agreed IDs without inspecting raw text.

## Report contribution

Explain how aspects and sentiment were labeled, how extraction was evaluated, what complaints were observed, and how opinion features were built. Clearly distinguish measured extraction accuracy, descriptive complaint counts, and recommendation improvement.
