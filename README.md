# Review-Aware Game Recommendation from Steam Reviews

This project studies game recommendation from public Steam review histories. It
combines collaborative signals from a user?game graph with aspect-level opinions
and review content, then evaluates whether these signals improve the ranking of
games that users later review positively.

## Project materials

- [Final report](output/submission/Group09_Finalreport.pdf) ?
  [Presentation slides](output/submission/Group09_Slide.pdf)
- [Interactive demo](demo/index.html) ? open the file in a browser to explore
  saved LightGCN recommendations, review examples and evaluation results.
- [Dataset and collection](docs/steam_data_collection.md) ?
  [Exploratory data analysis](reports/eda/Snapshot2_EDA.md) ?
  [Evaluation protocol](docs/evaluation_contract.md)
- [Experiment results](outputs/experiments/README.md) ?
  [Aggregate metrics](outputs/experiments/phase3_fusion_and_final/final_metrics.json) ?
  [Per-user rankings](outputs/experiments/phase3_fusion_and_final/final_per_user_ranks.json)

## Dataset and task

The study uses **9,782 reviews from 1,347 selected users across 100 games**.
Users have at least three distinct positively reviewed games in the training
history. The cohort consists of reviewers with accessible histories and does not
represent the entire Steam population.

The task is to rank previously unseen, warm games from the fixed catalogue. For
each eligible user, the target is the first qualifying later positive review.
Validation uses history before 1 January 2024 (565 targets); test refits on
permitted history before 1 January 2025 (406 targets). All methods use the same
candidate and seen-game rules. This is a retrospective review-ranking task, not
a prediction of every purchase or play session.

## Methods and findings

The project compares Popularity, Personalized PageRank, EASE, RP3? and LightGCN.
A review-aware linear reranker combines collaborative scores, lexicon-based
aspect features and TF-IDF/SVD content features. The collaborative-only reranker
provides a comparison without the aspect and content features.

| Test method | Recall@20 | NDCG@20 |
| --- | ---: | ---: |
| Popularity | 0.4187 | 0.1556 |
| Personalized PageRank | 0.4778 | 0.1795 |
| LightGCN | 0.5468 | 0.2358 |
| RP3? | 0.5887 | 0.2303 |
| Collaborative-only reranker | 0.5911 | 0.2316 |
| **Review-aware reranker** | **0.6084** | **0.2499** |

Compared with the collaborative-only reranker, the full model changes NDCG@20
by +0.0182, with a paired 95% user-bootstrap interval of [0.0064, 0.0300]. This
comparison measures aspect and content features together. Results vary across
target-game popularity groups; earlier test results were available during model
development. See the report for the experimental protocol and interpretation.

## Repository structure

| Path | Contents |
| --- | --- |
| `src/models/` | Collaborative models, opinion features and reranking |
| `src/webmining/` | Shared ranking evaluation |
| `scripts/` | Collection, preprocessing, experiments and EDA |
| `configs/` | Catalogue, sampling and model configurations |
| `outputs/` | Study dataset, evaluation views and recorded results |
| `demo/` | Browser-based demonstration with saved examples |
| `reports/` and `output/submission/` | Report and slide sources, figures and PDFs |
| `docs/` | Data, privacy and evaluation notes |
| `tests/` | Automated checks for data processing and model behavior |

Historical collection and experiment files remain in `outputs/` for provenance;
the links above identify the data and results used in the report.

## Setup and checks

Use Python 3.11?3.13. The original benchmark was run with Python 3.13 and CPU
PyTorch. From the repository root:

```bash
python -m venv .venv
# Activate .venv for your operating system, then:
python -m pip install -r requirements.txt
python -m unittest discover -s tests -q
python scripts/analyze_snapshot2_eda.py
```

The EDA script reads the tracked dataset and regenerates its summary and figures.
The demo uses precomputed data and needs no server or model download. Rebuilding
the report and slides requires XeLaTeX; run the commands from the repository root:

```bash
xelatex reports/Group9_FinalReport_Draft.tex
xelatex reports/Group9_FinalReport_Draft.tex
xelatex reports/slides/Group09_Slide.tex
xelatex reports/slides/Group09_Slide.tex
```

The saved final benchmark can be inspected without rerunning the test evaluation.
Some intermediate artifacts used in the original computation are not included;
see [experiment results](outputs/experiments/README.md) for details.
