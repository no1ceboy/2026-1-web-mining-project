# Review-Aware Recommendation from User-Generated Content

**Group 9 · Web Mining Capstone**

Steam reviews contain two kinds of information: the games people choose to recommend and what they say about those games. This project asks whether the first can support recommendations and whether opinions in the review text improve them. We collect and audit public Steam review histories, compare graph-based recommendation methods, and test two ways of extracting opinions.

## Start here

- [Report and presentation guide](docs/final_report_guide.md): the problem, evidence, results, narrative, and checks for the final report.
- [Interactive demo](demo/index.html): open in a browser to explore saved recommendation examples, reviews, and results. See the [demo guide](demo/README.md).
- [Recommendation experiment](outputs/evaluation_v2_reserve_20261211/graph_models/graph_models_report.md): Popularity, Personalized PageRank, and LightGCN on the shared split.
- [Opinion and recommendation comparison](outputs/deberta_snapshot2_exploratory/README.md): rule-based and DeBERTa-based opinion scores in LightGCN.
- [Opinion annotation status](outputs/opinion_assembly_20261213/README.md): available AI-generated drafts and their provenance.

## Dataset and findings

The selected Steam snapshot contains **1,347 reviewers, 9,782 reviews, and 100 games**. It is a cohort of selected active public reviewers, not a representative sample of Steam. The time-based benchmark has **565 validation users** and **406 test users**. The [collection audit](outputs/steam_history_reserve_handoff_20261209/sampling_report.md), [cleaning audit](outputs/steam_history_reserve_handoff_20261209/text_quality_audit.md), and [verification report](outputs/steam_history_reserve_handoff_20261209/verification_report.md) describe the selection and checks.

On test, LightGCN achieved **Recall@20 0.5468** and **NDCG@20 0.2358**, exceeding the Popularity and Personalized PageRank baselines. Adding rule-based opinions produced NDCG@20 **0.2376**; adding DeBERTa-based opinions produced **0.2318**. The differences relative to LightGCN are uncertain and do not establish that opinion features help. The opinion pipelines have not been evaluated against an independently human-validated reference, and test results were examined during development. Treat the comparison as exploratory. Source and split checks have not received the recorded human sign-off.

## Repository

| Path | Contents |
| --- | --- |
| `demo/` | Offline-capable presentation demo and instructions |
| `docs/final_report_guide.md` | Evidence and structure for the final report |
| `outputs/steam_history_reserve_handoff_20261209/` | Selected Steam snapshot, audits, and time-based splits |
| `outputs/evaluation_v2_reserve_20261211/` | Evaluation manifest, baselines, graph models, and rule-based opinion results |
| `outputs/deberta_snapshot2_exploratory/` | DeBERTa predictions, profiles, and ranking results |
| `src/`, `scripts/`, `configs/` | Collection, evaluation, recommendation, and opinion-mining code |
| `reports/` | Previous progress report and acquisition reports |

The repository also retains earlier pilots and plans for provenance. Do not combine them with the selected snapshot or present their results as the final benchmark.

## Run the demo and experiments

Open `demo/index.html` in a browser. It displays precomputed results and does not require a server, GPU, or API key. It does not generate recommendations for new users.

The graph models use `requirements-graph.txt`. Reproduction commands and model settings are recorded in the individual experiment reports. The full DeBERTa workflow is in `kaggle/deberta_full.py`, and its pinned source and model revisions are documented in the experiment report. Keep secrets, private profile lookup data, temporary crawl state, and model weights out of the repository.
