# Post-collection verification

Verified: 2026-12-09T07:12:39.636566Z.
Automated integrity: **PASS**. Planning gate: **False**.

Cohort: 1216 users / 8907 reviews.
Train positive edges: 6213; games: 99; median positive history: 4.0.
Train graph components: 1; largest node share: 100.00%.
Validation/test target users: 513/366.
Opinion-training text user coverage: 577/1216 (47.45%).

Checks cover hashes, IDs, user-item duplicates, historical availability, masked text, cohort training histories, held-out target exclusion, candidate sets, metadata and published identifier patterns.

- NOTE: Public prose contains documented identifier redactions; original source replay requires the encrypted local archive.
- NOTE: User and retained-review minima control batch-level stopping; aggregate history volume influences the final prefix length.
- NOTE: The registered sample-size/coverage planning gate is not met; valid data alone does not establish final model-quality feasibility.
- NOTE: Human source spot checks and aspect/sentiment validation remain separate from automated integrity checks.
- NOTE: Public day-level dates and inferred missing edit dates retain the documented source uncertainty.
