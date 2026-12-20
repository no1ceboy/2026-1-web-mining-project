# Opinion evidence assembly — 13 December 2026

This folder brings the available annotation drafts and experiment references together. They are AI-generated judgments, not independently human-labeled ground truth. Do not copy them into the human reference files or report extractor accuracy against them as human accuracy. The 200-review batch is a reserved evaluation sample; never tune the extractor or choose a new model based on these drafts or the test results.

| Worksheet | Source | Label rows | Assigned reviews with a draft | Annotator ID |
|---|---|---:|---|
| A1 | `outputs/member1_a1_handoff_20261212/A1_labels_ai_codex_eval_draft.csv` | 162 | 62 / 62 | ai_codex_eval_draft |
| A2 | `A2_labels_assistant_draft.csv` | 161 | 62 / 62 | assistant_direct_reading_A2 |
| A3 | `outputs/member3_a3_handoff_20261213/A3_labels_ai_codex_eval_draft.csv` | 191 | 62 / 62 | ai_codex_a3_eval_draft |
| A4 | `A4_labels_ai_codex_eval_draft.csv` | 170 | 62 / 62 | ai_codex_a4_eval_draft |

These four drafts cover **200 distinct reviews** across 248 worksheet assignments:
each pair of worksheets shares eight reviews. All four passed the existing
vocabulary and exact-evidence-span validation for their worksheets. This is a
format check, not semantic validation, completeness, or inter-annotator agreement.
The A4 draft was created by the same assistant that created A1 and a separate local
A2 draft, after other labels had already been viewed; shared reviews are therefore
not independent annotations. The integrated A2 draft is a separate artifact from
that local A2 draft. The original A1--A4 human label sheets remain unchanged and
empty. None of these drafts is an adjudicated human reference. Members may have
unpublished work, and Member 4 must decide how to handle provenance and review.

The rule-based extractor searches an aspect cue list and local sentiment words, with a negation rule. The prepared pretrained sentiment backend still uses the same cue list to identify aspects. A generative model or an end-to-end aspect extractor could identify aspect wording beyond that list, but neither has a verified held-out performance result here. If time allows, obtain a blinded human reference and compare fixed methods using the same reviews, without changing settings based on evaluation outcomes. Otherwise report outputs as exploratory and describe a limited independent human check honestly.

On A2 only, the existing evaluator compares the rule-based extractor with the assistant's AI labels: 67 matching review-aspect pairs, 45 rule-only and 35 assistant-only pairs; 38/67 matched pairs have matching sentiment. These are agreement counts, not precision/recall against human truth. The A2 draft and comparisons may contain errors and have been exposed to the team; they cannot serve as an untouched human benchmark.

The recommendation experiment is in `outputs/evaluation_v2_reserve_20261211/graph_models/`. Snapshot 2 contains 1,347 users and 9,782 reviews; its evaluation manifest remains provisional pending human source review and owner sign-off. On 406 test users, mean Recall@20 is 0.4187 for Popularity, 0.4778 for PPR, and 0.5468 for LightGCN. LightGCN with unvalidated rule-based opinions also has Recall@20 0.5468; NDCG@20 changes from 0.2358 to 0.2376. The paired user bootstrap interval for the NDCG change is [-0.0018, 0.0055], and 59.38% of candidate pairs fall back to LightGCN. These numbers do not establish an opinion benefit. They are not evidence of performance for all Steam users.

Decision: prioritize opinion coverage and trustworthy evaluation rather than a broad recommender search. Do not use the visible test results to select new models. The lightweight `demo/index.html` is a presentation aid for already saved results, not a live recommendation service. It does not invent user recommendations or claim opinions are validated.
