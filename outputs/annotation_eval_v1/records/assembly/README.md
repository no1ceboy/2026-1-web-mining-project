# Aspect annotation records

The annotation assignments cover 200 distinct reviews. The review assignments
overlap, so the 248 assignment records are not 248 independent reviews. The
stored entries include model-generated suggestions; original annotator IDs,
notes and evidence remain in the CSV files. Review overlapping assignments and
resolve differences before treating the records as a single reference set.

| Assignment | Records | Label rows | Reviews covered |
| --- | --- | ---: | ---: |
| A1 | [Labels](../A1/A1_labels_ai_codex_eval_draft.csv) | 162 | 62 |
| A2 | [Labels](A2_labels_assistant_draft.csv) | 161 | 62 |
| A3 | [Labels](../A3/A3_labels_ai_codex_eval_draft.csv) | 191 | 62 |
| A4 | [Labels](A4_labels_ai_codex_eval_draft.csv) | 170 | 62 |

Validation checks cover the allowed vocabulary and exact evidence spans. They
do not by themselves establish semantic accuracy or inter-annotator agreement.
The [aspect guide](../../../aspect_guide_v0.md) describes the taxonomy.
