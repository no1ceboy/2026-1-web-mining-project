# Full project plan: Review-Aware Recommendation from User-Generated Content

Group 9 | Steam review study | 8 December 2026

## Purpose

The progress report established that collection, preparation, and three ranking methods run together. The final study must answer two questions with measured results: which game aspects reviewers criticize, and whether those opinions improve personalized game ranking. The project retains Steam collection, link analysis, LightGCN, and opinion mining. Information retrieval remains outside its scope.

Repository inspection on 8 December found the recorded pilot unchanged: 54 selected users, 554 reviews, 22 validation users, and 23 test users. The 10,000-review collection is a separate sample taken by game; it cannot replace complete user histories. Human annotation is unfinished, and no opinion-augmented ranking result has been recorded. This status describes the repository, not any unpublished work by team members.

## Data collection target

Operational amendment, Dec 8: the collection owner authorized a separate `full_v2`
configuration targeting approximately 20,000 whole-history reviews and 2,200 users,
with 9,000-profile/18,000-request ceilings and a 1,500/500/500 planning gate.
See [collection status](data_collection_status.md). The original `full_v1` targets below
remain the team planning baseline; both preserve the catalogue, time cutoffs,
100-profile batch checks, evaluation-owner approval, and Dec 10 stop deadline.

Use the existing full-collection configuration, keeping the 100-game catalogue and chronological rules fixed. Aim for 1,000 users with at least three positive training games and approximately 10,000 reviews from their observed histories. Review count is a planning estimate, not a per-game quota or a reason to discard parts of histories.

The existing minimum planning requirements are 500 selected users, 100 eligible validation users, 100 eligible test users, and more than 20 candidate games per evaluation user. These are team planning thresholds, not a guarantee of statistical reliability. Report uncertainty with final results.

Run collection in batches of 100 profiles and inspect completion rates, qualifying users, evaluation-user counts, and eligible text after each batch. Preserve negative, short, and non-English reviews in the interaction history. Apply text restrictions only to opinion analysis. Select users from training evidence; never require a future positive review for inclusion.

The configuration caps collection at 4,000 profiles and 6,000 HTTP attempts, with two seconds between requests. At the request cap, spacing alone takes about 3 hours 20 minutes; network delays, retries, and parsing add time. This is a budget calculation, not a measured completion estimate. Stop at the configured limits and review the result. Do not change dates or selection rules after examining model scores.

Use a new output directory, preserving the progress-report dataset. The commands and exact configuration are documented in [sampling_design.md](sampling_design.md). Complete the existing 20-review source, date, and content check before final historical claims.

## Parallel ownership

| Owner | Work that starts immediately | Final handoff |
|---|---|---|
| Member 1: collection | Resume public-profile collection in bounded batches; review the 20 source examples; report failed and incomplete profiles | Versioned histories, source records, collection counts, and completed source checks |
| Member 2: cleaning and evaluation | Prepare audits for the larger sample, confirm chronological rules, and export opinion text separately for each prediction cutoff | Frozen data and split, quality report, shared evaluator, Popularity baseline, and opinion input files |
| Member 3: recommendation | Prepare PPR and LightGCN runs for a configurable dataset, repeated seeds, runtime recording, and opinion-score joins using the pilot | Comparable ranking results and the LightGCN opinion experiment |
| Member 4: opinion mining | Complete the 50-review development labels, compare the rule-based and pretrained extractors, and define the evaluation sample | Human labels, extraction metrics, aspect findings, and review-supported opinion features |

All members help with independent labeling and final interpretation. Member 2 can develop audits and the text exports on the pilot while collection continues. Member 3 can prepare the experiment runner and score interface on the pilot. Member 4 can finish development annotation using existing reviews. Final comparable measurements wait for the frozen dataset.

## Opinion evidence

Use the existing 50-review batch for refining the category guide and extraction rules. Independently label its 15 shared examples before comparing judgments. Then label a separate evaluation sample of about 200 reviews spanning the game catalogue, recommendation votes, and text lengths. Record how it was selected. Have a second annotator label a shared subset independently, resolve disagreements, and report agreement.

Compare the rule-based extractor and pretrained sentiment model on the same reserved reviews. Report aspect detection and aspect-sentiment precision, recall, and F1. Both current implementations rely on the same aspect cue list; record cases where the cue list misses an aspect. Model-generated labels are drafts until reviewed by people.

For the question of why reviewers dislike games, report negative aspect mentions among negative recommendations, with review counts and denominators. Include supporting text and examples of extraction errors. These findings describe stated complaints, not proven causes of user behavior. If the annotation sample deliberately overrepresents negative reviews, do not use its raw proportions as estimates for the whole collection.

## Final recommendation experiment

Compare four configurations on identical users, targets, candidate games, and dates:

1. Popularity.
2. Personalized PageRank.
3. LightGCN.
4. LightGCN combined with validated aspect-opinion scores.

Select settings and the opinion weight using validation data only. The previously viewed pilot test results are development evidence; document their prior use when describing the final evaluation. Freeze the final evaluation protocol before new model tuning.

Export opinion reviews available before each prediction cutoff. The current pilot text file only covers the earlier cutoff, so the later prediction period needs its own permitted text view. User profiles, game profiles, and graph edges must exclude future reviews and later edits.

Report Recall and NDCG at 10 and 20, evaluation-user counts, candidate sizes, training time, and opinion-feature coverage. Repeat LightGCN with three seeds. Compare plain and opinion-augmented LightGCN using matched seeds and users; report paired uncertainty. Show results both for all eligible users and for the subset with opinion evidence, using the same subset for both methods. Include a control with the opinion weight set to zero, which must reproduce the base ranking.

## Order of completion

1. Start a collection batch while Members 2–4 prepare their existing components and annotations.
2. Review data yield, historical availability, text coverage, and extraction errors before committing to the remaining collection budget.
3. Freeze the final dataset and validation/test protocol; publish the audit and counts.
4. Finish reserved annotation evaluation, choose the extractor using development evidence, and build permitted opinion profiles.
5. Run the four ranking configurations, interpret successes and failures, and produce the final report and presentation.

The final deliverables are the report, presentation, source repository, dataset documentation, annotations, and reproducible experiment results. No new demonstration application is assumed. The deadline is 13 December 2026. The schedule below assumes each member can contribute approximately 3–4 focused hours per day; availability has not been confirmed.

## Submission schedule: 8–13 December

| Date | Parallel work | Required handoff |
|---|---|---|
| 8 December | Member 1 starts bounded collection. Member 2 prepares the expanded-data audits and separate text exports for both prediction dates. Member 3 checks configurable dataset inputs and the opinion-score interface. Member 4 finishes the annotation guide and development examples. | First collection batch with counts, agreed input/output fields, annotation instructions, report outline |
| 9 December | Member 1 continues within the configured budget and completes source checks. Member 2 measures eligible evaluation users and text coverage. Member 3 runs the larger preliminary data through the shared evaluator. Member 4 runs both extractors on development examples. All members begin manual evaluation labels. | Data-yield decision, initial larger-data run, reserved annotation sample and assigned reviews |
| 10 December | Finish collection and audits; finalize the dataset, split, and text views by 18:00 local time. Finish independent labels and resolve disagreements. Prepare final model settings using validation data. | Fixed dataset and file hashes, final split counts, human reference labels, extractor decision |
| 11 December | Run the four ranking configurations, including three matched LightGCN seeds. Measure extraction quality and opinion coverage. Select the combination weight on validation before final test scoring. | Saved metrics, runtime, uncertainty, comparison figures, complaint examples |
| 12 December | All members write and review results. Member 2 coordinates the report; each owner checks their section against saved evidence. Prepare slides and repository instructions, then rehearse. | Complete report and slides, reviewed repository, consistent numbers across all deliverables |
| 13 December | Proofread, check final files and links, rehearse briefly, and submit before the actual course cutoff. | Submission package; no planned collection or model tuning |

The collection goal remains 1,000 eligible users, but 10 December at 18:00 is the stop date even if that goal is unmet. Review the existing 500/100/100 planning requirements on 9 December using observed counts. If yield is low, document the attainable sample and constrain the conclusions; do not spend the writing day chasing a row target or change the selection rule using model results.

Aim for 200 separate evaluation reviews after the 50 development examples. Divide the primary labels across all four members (about 50 each), plus 40–50 shared reviews for independent second labeling. Select and reserve these reviews before tuning extraction rules, including examples with no aspect cue. Do not expose second annotators to another annotator's labels or model suggestions before independent labeling. Member 4 coordinates disagreements and reports how the sample was drawn. If capacity is lower, reduce the annotation target openly before evaluation and report class counts; do not label model output as human judgment.

Do not add another data source, another recommender family, a new application, or a broad parameter search during this sprint. If opinion integration fails, complete the three working recommenders and the independently evaluated opinion analysis, and state that the combined experiment is unfinished. If the combined method runs but does not improve ranking, report that measured result.
