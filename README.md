# Review-Aware Recommendation from User-Generated Content

**Web Mining Capstone | Progress report, 23 November 2026**

## Project summary

For the final presentation, open the [interactive ReviewLens demo](demo/index.html) in a browser; see its [usage guide](demo/README.md). The [opinion evidence summary](outputs/opinion_assembly_20261213/README.md) records available annotation drafts. The [DeBERTa recommendation comparison](outputs/deberta_snapshot2_exploratory/README.md) evaluates a second opinion method; its outputs are not yet human-validated.

This project studies whether public Steam reviews can support game recommendations and whether aspect-level opinions in review text add useful evidence beyond a review's overall recommendation vote. The study combines web data collection, link analysis, recommendation, and opinion mining. Information retrieval is outside the project scope.

For this progress checkpoint, the deliverables are a formal report, reproducible source code, and documented datasets. The report separates pilot evidence from results that still require validation.

## Current progress

**Active Final Benchmark (Dec 11 — Member 2 Handoff):** The evaluation owner selected the reserve snapshot in `outputs/steam_history_reserve_handoff_20261209/` (**1,347 users, 9,782 reviews, 565 validation and 406 test users**; do not combine with earlier snapshots) as the shared benchmark for final Member 3 and Member 4 runs. See [outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json](outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json) and [outputs/evaluation_v2_reserve_20261211/member2_handoff_report.md](outputs/evaluation_v2_reserve_20261211/member2_handoff_report.md) for verified hashes, cleaning audit results, Popularity baseline metrics, and exact reproduction commands. Human source spot-checks (`0/20`) and human aspect annotations remain pending.

This branch, `member1/data-collection`, submits the collection scripts, one current
team handoff, source evidence and acquisition report. Intermediate full_v2 trial
snapshots and duplicated progress logs are omitted from its current tree; their
history remains on main. Existing team work is retained. A separately versioned,
fixed-budget backup extension is now authorized; see the
[reserve collection plan](docs/reserve_collection.md). It does not replace the
frozen handoff or approve an evaluation split.
The backup finished at its 500-additional-profile ceiling: **1,347 users / 9,782
reviews**, saved as one [reserve handoff](outputs/steam_history_reserve_handoff_20261209/).
See the [reserve closeout report](reports/data_collection_reserve_20261209.md).
No collector remains running; the original handoff is preserved.

Collection update, 9 December: the owner restored the original team plan and
stopped the expanded controller. The active collection target is 1,000 users and
approximately 10,000 reviews, with the original 500/100/100 minimum planning gate.
The [collection status and instruction review](docs/data_collection_status.md) records
the current handoff, limits, and open checks. A verified partial snapshot is available
in `outputs/steam_history_team_handoff_20261209/`: 1,216 selected users,
8,907 reviews, 513 validation and 366 test users. The source retains its actual
expanded-run provenance. Independent semantic QA passed all 19 check groups;
30 read-only source comparisons matched current public pages. Human source checks
and final split approval remain open. See the [Vietnamese handoff guide](docs/team_handoff_explained_vi.md)
for the task, data dictionary, adequacy assessment and concrete remaining steps,
and the [acquisition report](reports/data_acquisition_team_handoff.md) for report-ready text.

- The Steam history pilot contains 54 selected users, 554 reviews, and 95 games. It is too small to meet the registered evaluation gate of 500 users and at least 100 eligible validation and test users.
- The shared chronological evaluator, data-quality audit, and Popularity baseline are implemented.
- Personalized PageRank and LightGCN have been run on the same pilot split. Results are exploratory because the test set has only 23 users.
- The aspect categories, rule-based text extractor, annotation tools, and proposed opinion feature are in the repository. Human annotation and extraction-quality evaluation are not complete, so no validated opinion result is available.

See the [progress report source](reports/Group9_ProgressReport.tex) and [PDF](output/pdf/Group9_ProgressReport.pdf) for the project statement, datasets, results, and next steps.

## Research questions

1. How do Popularity, Personalized PageRank, and LightGCN rank held-out games under the same time-based evaluation?
2. Which aspects are discussed positively or negatively in reviews, and how accurately can those opinions be extracted?
3. After opinion extraction is validated, does adding aspect-level evidence improve LightGCN ranking?

## Repository map

| Path | Contents |
|---|---|
| reports/ | Editable progress report source |
| output/pdf/ | Rendered progress report |
| src/webmining/ | Shared data loader and ranking evaluation |
| src/models/ | Personalized PageRank and LightGCN implementations |
| scripts/ | Collection, audit, baseline, graph-model, and opinion-mining scripts |
| configs/ | Versioned collection and model settings |
| outputs/ | Versioned datasets, audit reports, pilot metrics, and opinion-mining artifacts |
| docs/ | Sampling design, evaluation protocol, project status, and role guides |

## Data versions

The repository preserves distinct Steam datasets and immutable history checkpoints.
Do not combine them to increase graph coverage.

- The 200-review pilot supports early collection and opinion-taxonomy development.
- The 10,000-review quota snapshot supports source and text-pipeline checks. Its reviewer overlap is too low for the current recommendation benchmark.
- The v3 history sample is the current ranking pilot. It preserves observed histories for selected users and uses time-based evaluation windows.
- The December 9 team handoff contains 1,216 users and 8,907 reviews. It meets the
  original numerical team gate; technical checks are complete, while human source
  verification and evaluation-owner acceptance remain pending. Use this separate
  snapshot for the proposed final handoff rather than appending it to the pilots.

The v3 sample is not representative of all Steam users. The sample-size target and public-source spot-check remain incomplete. The full sampling rules are in [docs/sampling_design.md](docs/sampling_design.md), and the current counts are in [the sampling report](outputs/steam_history_v3/sampling_report.md).

## Reproduce the pilot analyses

From the repository root, install the Python packages needed for the selected analysis. The graph-model CPU environment is specified in requirements-graph.txt.

    python -m pip install -r requirements-graph.txt
    python scripts/audit_history_quality.py
    python scripts/run_popularity_baseline.py --pilot-smoke
    python scripts/run_graph_models.py --pilot-smoke

The rule-based opinion extractor and validation tools are described in the [Member 4 guide](docs/team_guides/member4_opinion_mining/README.md). Opinion outputs are exploratory until compared with human labels.

To rebuild the PDF with Tectonic (Times New Roman is used to render Vietnamese names):

    tectonic --outdir output/pdf reports/Group9_ProgressReport.tex

## Shared data rules

- Keep raw records separate from processed views and preserve the source fields.
- Hash reviewer identifiers consistently; do not store raw SteamIDs, credentials, or API tokens.
- Preserve negative reviews for text analysis. Only positive interactions form recommendation graph edges.
- A missing review is unknown feedback, not a verified dislike.
- Keep Steam's overall vote separate from sentiment inferred for individual review aspects.
- Build training histories and opinion profiles only from information available before each evaluation cutoff.

## Team workstreams

For the December 13 final submission, use the [final-project task guides and schedule](docs/final_project/README.md). These supersede the checkpoint role guides for current assignments. The [full-project plan](docs/full_project_plan.md) explains the study design.

| Workstream | Main responsibility |
|---|---|
| [Data Collection](docs/team_guides/data_collection/README.md) | Steam collection, source provenance, and coverage checks |
| [Member 2](docs/team_guides/member2_data_evaluation.md) | Data preparation, shared split, evaluator, and baseline |
| [Member 3](docs/team_guides/member3_graph_models/README.md) | Personalized PageRank and LightGCN |
| [Member 4](docs/team_guides/member4_opinion_mining/README.md) | Aspect taxonomy, opinion extraction, and human validation |
