# Final report and presentation guide

This guide brings the final evidence together for the report writer and group reviewers. Use the course's required format and submission rules where they differ from this suggested structure.

## The story

Players use reviews both to express an overall view and to discuss particular parts of a game. A positive vote alone does not explain whether the player liked the gameplay, had technical problems, or thought the price was fair. Meanwhile, review histories connect people to games and can support recommendations. The project therefore asks two related questions:

1. Can links between reviewers and games rank games a reviewer later likes?
2. Can aspect-level opinions extracted from reviews improve that ranking?

The project collects public Steam review histories and investigates both questions. Its conclusion is nuanced: the graph-based model outperforms the two simpler baselines on this test set, while the current opinion features do not demonstrate a reliable improvement. The opinion experiments show the challenge of turning varied, often short review text into features with sufficient coverage. This is an observed result and a possible explanation to investigate, not proof of why the models behaved as they did.

## Suggested report structure

### 1. Introduction and problem

Explain the gap between a review's overall recommendation and its detailed text. Define the task as ranking previously unseen games for reviewers, with a separate question about whether opinions on aspects add useful information. Identify the contribution as a comparative empirical study using collected web data, graph methods, opinion extraction, and a small presentation system. Do not claim a new algorithm or causally explain dislikes.

### 2. Data collection and preparation

Describe the public Steam review and reviewer-history sources and the sampling process. The selected snapshot contains **1,347 users, 9,782 reviews, and 100 games**. State that the cohort consists of selected active public reviewers; it is not representative of all Steam users. Preserve the distinction between the larger acquisition pool and the selected cohort.

Explain the checks for review IDs, user–game pairs, feedback consistency, dates, and text quality. The snapshot has 9,187 positive and 595 negative overall votes, 68 blank texts, and 7,540 texts under 20 tokens. Short and blank reviews can still provide interaction evidence; the opinion text view has separate eligibility rules. Repeated text and promotional signals are flags, not proof of spam. The raw and processed data and audits are linked from the [repository overview](../README.md).

Explain the temporal evaluation: validation uses data available before 2024-01-01, and test uses a refit history before 2025-01-01. The relevant windows have **565 validation users** and **406 test users**. Held-out targets are excluded from each user's previous-review mask. When describing review-text availability, disclose that source pages have day-level dates and some missing edit dates are assumed unedited. Automated integrity checks passed; human source attestation and the recorded owner sign-off remain pending. A separate AI-assisted source check compared 20 current public pages, but is not human attestation and does not establish every historical review version.

### 3. Methods

Explain the user–game graph and why links can reveal shared interests. Compare the Popularity baseline, Personalized PageRank, and LightGCN. Describe what each method uses and how it ranks candidates; give equations only where they clarify the method and define every symbol.

Explain aspect-level opinion extraction separately. The rule-based method uses aspect cues and local sentiment rules. The pretrained DeBERTa model detects aspect terms and sentiments; a fixed cue mapping then assigns detected terms to the project's categories. Build profiles from texts available before each cutoff, excluding target reviews. The full DeBERTa extraction input contains **1,847 pre-test reviews**, a subset of the 9,782 interaction records.

For a candidate user–game pair with an opinion score, the experiment combines the normalized LightGCN score and the opinion score with weights 0.6 and 0.4. The 0.4 opinion weight was chosen on validation NDCG@20. Where no opinion score exists, the method falls back to the LightGCN ranking score. Explain what the opinion score represents rather than suggesting that it predicts an individual user's actual reaction with certainty.

### 4. Experiments and findings

Explain that the shared evaluator ranks eligible, previously unseen catalogue games and checks the rank of a later positively reviewed target. Recall@K reports whether the target appears within the first K; NDCG@K gives more credit to a higher position. All methods share candidate sets and splits. LightGCN results average seeds 2026, 2027 and 2028.

**Test results: 406 users**

| Method | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity | 0.2438 | 0.1117 | 0.4187 | 0.1556 |
| Personalized PageRank | 0.2660 | 0.1262 | 0.4778 | 0.1795 |
| LightGCN | 0.3695 | 0.1915 | 0.5468 | 0.2358 |
| LightGCN + rule-based opinions | 0.3752 | 0.1946 | 0.5468 | 0.2376 |
| LightGCN + DeBERTa-based opinions | 0.3530 | 0.1843 | 0.5419 | 0.2318 |

LightGCN leads the base methods on all four test metrics, but PPR leads them on validation. The rule-based NDCG@20 change from LightGCN is **+0.0018**, with a paired 95% bootstrap interval **[-0.0018, 0.0055]**. The DeBERTa-based change is **-0.0040**, with interval **[-0.0086, 0.0003]**. Both intervals include zero. They compare each opinion pipeline with LightGCN, not directly with each other. The test results had been examined during development, so call the comparison exploratory rather than an untouched final test.

Explain coverage alongside scores: rule-based opinion profiles cover **166 of 406** test users and 15,121 of 37,225 eligible user–game pairs; DeBERTa profiles cover **125** users and 11,395 pairs. For other pairs the model falls back to LightGCN. DeBERTa detected 11,328 retained terms on the 1,847 pre-test reviews: 2,318 uniquely mapped, 8,982 unmatched, and 28 ambiguous. Unmatched terms are not automatically wrong. The experiment evaluates the complete extraction and mapping pipeline, not DeBERTa in isolation.

Use one or two actual review examples to make the opinion task understandable, and explain any disagreement between systems. The [demo](../demo/index.html) provides three examples. The [50-review diagnostic](../outputs/end2end_development/README.md) compares model outputs with an unreviewed AI draft; it does not provide human-grounded accuracy. Do not present AI draft labels as manual labels. The combined available drafts cover 162 distinct reviews; the fourth worksheet has no recorded labels in the assembled handoff. Do not imply all 200 reviews have been independently annotated.

### 5. Discussion and conclusion

Connect the findings back to the questions: graph information is useful for this selected cohort and test period, but the observed opinion-score changes do not establish an improvement. Discuss the many short reviews, selected reviewer population, opinion coverage, category mapping, lack of human validation, and the previously observed test results as constraints on interpretation. These are reasons to qualify conclusions, not reasons to invent a stronger result. Do not report a definitive list of why Steam users dislike games without validated aspect-level evidence.

## Presentation flow

1. Show the problem: a vote says whether a review is positive; review text may explain which aspects a player discusses.
2. Show the collected data, selection, and chronological split.
3. Explain the graph and recommendation task, then show the base-method comparison.
4. Show an actual review and the two opinion outputs, then explain how the extracted scores enter the ranking.
5. Show the opinion-augmented comparison and coverage; state that the small NDCG differences are uncertain.
6. Demonstrate a saved recommendation case and end with the conclusions and scope of the evidence.

The demo is a presentation of precomputed experiment cases, not a live service or a recommendation for a new user. Include the repository link, member names and IDs, and any required citations and source attribution in the submitted report and slides.

## Group review before submission

The collection owner checks sources and sampling; the cleaning/evaluation owner checks counts, timestamps and splits; the recommendation owner checks metrics and formulas; and the opinion owner checks methods, examples and label provenance. The report owner checks that the slides use the same snapshot, numbers, and conclusions as the report. Earlier pilot results and older planning files remain in the repository for history and should not be substituted for the final benchmark.
