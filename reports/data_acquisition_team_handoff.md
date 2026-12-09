# Data Acquisition and Handoff

Prepared for the final group report, 9 December 2026. This section describes the
actual handoff; it does not replace the November progress-report snapshot.

## Source and acquisition

The study uses public Steam reviews from a fixed catalogue of 100 games. Historical
positive English seed records before 1 January 2024 discovered candidate reviewers.
Candidates were ordered by distinct training-game seed evidence, then a fixed hash
priority. Accessible public profile histories were paginated within registered
limits. A complete history here means a complete observed accessible listing
within those limits, not a user's entire purchase/play history.

Acquisition retained stable review IDs and consistently hashed account IDs. Raw
account lookup state and replay archives are Windows-DPAPI-encrypted outside Git.
The public export redacted Steam profile URLs in three review texts without
changing review IDs, interactions or dates. Its transformation manifest preserves
source/public hashes and the encrypted-original archive identifier.

## Cohort and observed counts

The run discovered 26,701 seed candidates and attempted 3,633 profiles: 3,474 were
complete, 109 exceeded the page cap, and 50 were unavailable. Selection required
at least three distinct positive catalogue games available in training and the
historical seed observed in that history. No individual needed a future target.

The public discovery snapshot has 15,299 rows. Row-level processing retains 8,907:
5,719 rows belong to users outside the selected cohort, 636 selected-user rows
precede the observation window, and 37 selected-user rows are unavailable by its
end. These are disjoint row-flow counts, distinct from profile/user exclusions.
The retained cohort has 1,216 users and 100 observed games, with 8,344 positive
and 563 negative recommendations. Negative, short, blank and multilingual reviews
are retained as interaction evidence. Repeated phrases are not duplicate rules.

The source was acquired under the earlier authorized full_v2 expansion, with
7,590 HTTP attempts. This exceeds the original 6,000-attempt template and must not
be reported as a literal full_v1 crawl. The owner later restored the original
1,000-user / approximately 10,000-review team scope and stopped collection at a
saved batch boundary. Actual retained size is 8,907, not an invented 10,000.

## Historical views and evaluation interface

Observation spans 1 January 2020 to before 21 November 2026. Validation predicts
the first eligible warm, previously unseen positive review during 2024 from
history before 1 January 2024. Test uses refitted history before 1 January 2025
and targets within the remaining observation period. Previously reviewed games,
including negative and pre-study reviews, are excluded from candidates.

Training has 6,492 review rows and 6,213 distinct positive edges across 1,216 users
and 99 warm games. Refit has 7,919 rows and 7,486 positive edges across 100 games.
Validation/test contain 513/366 users, with candidate ranges 72–96/72–97. These
pass the original 500-user and 100/100 holdout numerical planning gate. Final split
acceptance remains the evaluation owner's responsibility.

Most source timestamps have day precision. Conservative bounds require historical
availability before prediction; matching API seed interactions can retain exact
seconds while their public text keeps its own availability bound. Training masks
332 text fields whose interaction labels are available earlier than their public
text bounds. Public pages without an edit date are assumed unedited conditional
on the UI; neither a current page nor a day bound reconstructs deleted/old versions.

## Text quality and source verification

There are 6,849 reviews shorter than 20 whitespace tokens (76.9%), 48 blank texts,
and 258 repeated normalized-text groups with 1,418 excess occurrences. These are
descriptive flags, not human-authenticated spam labels. Eligible English text
before validation/test cutoffs totals 1,308/1,704 reviews. Training text covers
577 of 1,216 users; refit text covers 636. Extracted aspect evidence may be sparser.

Independent semantic checks reconstructed cohort membership, history sets, source
field fidelity, masks, held-out target choices and opinion views; all 19 check
groups passed. All protected snapshot hashes match. The common loader and graph
coverage preflight read the handoff without training models or computing new
ranking scores.

Read-only verification independently compared the existing 20-review sample with
individual public review pages. Since all 20 were positive recommendations, ten
additional diagnostic cases included five negatives, a blank body, a visible edit,
an exact API seed, non-English text and repeated text. All 30 matched source
identity, game, vote, displayed-date bounds and normalized public text. These are
machine comparisons against the current source, not human reference labels or
proof of every historical version. The original human CSV remains unfilled.
The verification used 34 read-only requests, including probes and robots checks,
logged separately from the frozen acquisition. Collection was not resumed.

## Limitations and acceptance

The catalogue and complete active-reviewer cohort are conditional samples. English
positive seed discovery, current public accessibility and page caps introduce
selection/nonresponse bias; no platform-wide positive-rate or cold-start claim
is made. During the expanded run a joint user/review stopping revision was
registered, so aggregate history volume could influence final prefix length; the
run ultimately closed at the owner's scope restoration, before those expanded
goals were met. Preserve this lineage with all results.

The dataset is sufficient for the group's bounded course comparison, but text
coverage, historical uncertainty and model-difference uncertainty limit claims.
Human source verification, independently labeled extraction evaluation, and
evaluation-owner acceptance remain open. A ready freeze proposal, data dictionary,
task matrix and private human review form are provided. No final approval or
gold labels were generated by the assistant.
