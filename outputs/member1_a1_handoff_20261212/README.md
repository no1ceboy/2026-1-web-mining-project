# A1 data-collection and annotation handoff

Prepared locally at the collection owner's request, for the team to review.
The benchmark is Snapshot 2, `outputs/steam_history_reserve_handoff_20261209/`
(1,347 users, 9,782 reviews), with evaluation manifest
`outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json`.

## Source verification

- `source_check_snapshot2_ai_assisted.csv`: 20 review IDs with game, vote,
  displayed-date bounds, text-comparison and AI text assessment results.
- `source_verification.json` / `.md`: machine comparisons on the original
  Snapshot 2 spot-check sample against the current public individual review pages.
  All 20 machine comparisons passed. `source_verification_requests.jsonl` contains
  the separate verification request log; these are not acquisition requests.
- Language and meaningfulness are AI assessments, and eight short/joke reviews
  are marked uncertain for meaningfulness. Current pages cannot establish all
  prior review versions. This is AI-assisted checking, not human attestation.
  The original `source_spotcheck_template.csv` and protected source files remain
  unchanged; Member 2 retains the final acceptance decision.

## A1 aspect/sentiment annotations

- `A1_labels_ai_codex_eval_draft.csv` contains 162 proposed rows for all 62 A1
  reviews, with `review_id,annotator_id,aspect,sentiment,evidence,notes`.
- `annotator_id=ai_codex_eval_draft` identifies these as AI-generated suggestions
  for A1, not independent human gold labels. The source worksheet and guide are
  from `origin/member4/final-opinion` at `65800e9`.
- Every non-empty evidence span matches the corresponding original review and
  the annotation validator passes. This checks format and span membership, not
  semantic accuracy. `uncertain` flags cases to review.
- The user's authorization to use an LLM was given after the written held-out
  annotation protocol. Member 4 must be told this provenance and decide how to
  handle evaluation and agreement claims. This file is visible on the branch;
  other annotators should not inspect it before their independent labeling.

## Assignment and provenance

Member 1 owns collection/source checking and the A1 assignment; the assistant
performed the read-only source comparisons and produced the draft labels. Member
2 audits and decides benchmark acceptance. Member 4 owns annotation evaluation
and adjudication. The user confirmed A1 may use an LLM; no human confirmation or
owner approval is inferred from this package.

The source comparison result, source request log, and draft labels are shareable
artifacts. Private Steam profile links, local HTML, DPAPI state, live crawler data,
and the later 1,480-user local snapshot are not included.
