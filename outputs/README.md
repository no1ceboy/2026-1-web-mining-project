# Research and data artifacts

This directory contains versioned source data, derived evaluation views, and pilot results. The v3 history sample is the current recommendation-evaluation dataset. Other snapshots are retained for source assessment and opinion-method development; they must not be combined with v3.

## Steam datasets

| Dataset | Contents | Intended use |
|---|---|---|
| steam_pilot.jsonl | 200 recent reviews from five games | Early crawl and opinion-taxonomy development |
| steam_100games_v1/ | 10,000 recent reviews sampled by a per-game quota | Collection, metadata, and overlap assessment; not the ranking benchmark |
| steam_history_v3/ | 554 historical reviews from 54 selected users across 95 games | Current ranking and opinion-feature feasibility pilot |
| steam_history_team_handoff_20261209/ | Current team handoff: 15,299 source rows; 1,216 users, 8,907 cohort reviews, 100 games | 513 validation / 366 test users; original numerical gate met; source retains expanded-run provenance |
| steam_history_full_v2_joint_v1_profiles_01510/ | Retired expansion baseline: 7,349 source rows; 636 users, 4,823 cohort reviews | Preserved joint-policy baseline; expansion is no longer active |
| steam_history_full_v2_public_v1_profiles_00910/ | Earlier full_v2 public export: 5,121 source rows; 472 selected users, 3,717 cohort reviews, 100 games | Preserved 910-profile handoff; original snapshot ID and hashes retained |
| steam_history_full_v2_public_v1_profiles_00110/ | Earlier public export: 984 source rows; 92 selected users, 856 cohort reviews, 99 observed games | Preserved 110-profile handoff; do not combine snapshots |
| steam_history_full_v2_checkpoint_20261208/ | Earlier full_v2 handoff: 91 raw rows; 6 selected users, 78 cohort reviews, 48 observed games | Preserved checkpoint; includes 355 HTTP attempts |
| steam_history_full_v2_batch_00010/ | Earlier checkpoint of the same 91 raw reviews, with 346 HTTP attempts | Preserved first handoff; do not combine it with the later checkpoint |

Collection stopped on 9 December after the owner restored the original team plan.
The approximately 10,000-review target is soft; actual retained size is 8,907.
Human source verification and evaluation-owner approval remain open.
See [current status](../docs/data_collection_status.md).
The mutable `steam_history_full_v2/` directory is excluded from Git; use frozen snapshots
for downstream analysis. The new collection and v3 must remain separate.

The v3 split files are accompanied by a manifest, file hashes, target lists, and seen-game masks. Do not edit these files in place. A revised collection or split must use a new dataset version.

## Evaluation results

- steam_history_v3/popularity_baseline_pilot.json contains the Popularity baseline.
- graph_metrics.json contains the Popularity, Personalized PageRank, and LightGCN pilot results on the shared evaluator.
- graph_coverage.md documents graph and candidate coverage.
- steam_history_v3/evaluation_owner_review.md records the shared split contract and explains why these results are smoke evidence only.

The v3 pilot has 22 validation users and 23 test users. The planned sample-size requirement is at least 500 users overall and at least 100 eligible users in each evaluation window. The requirement has not been met; do not describe these metrics as final evidence of model quality.

## Opinion-mining artifacts

- aspect_guide_v0.md defines the current aspect categories and annotation rules.
- annotation_batch_v0.csv contains 50 development reviews; the separate gold-label file is still empty.
- aspect_annotations_v0_claude_draft.csv is machine-generated draft material and is not ground truth.
- opinion_validation_v0.md records the current extraction and human-validation status.
- opinion_feature_spec_v0.md defines a proposed LightGCN opinion feature. It has not been validated or evaluated as a final model.
- opinion_profiles_v0/ contains exploratory lexicon-based profiles and coverage counts.

## Reproduction commands

Run from the repository root:

    python scripts/audit_history_quality.py
    python scripts/run_popularity_baseline.py --pilot-smoke
    python scripts/run_graph_models.py --pilot-smoke
    python scripts/opinion_select_batch.py
    python scripts/opinion_extract.py --backend lexicon --input outputs/steam_history_v3/opinion_train_candidates.jsonl --output outputs/opinion_profiles_v0/cohort_extraction_lexicon.jsonl

The opinion extractor outputs are not accuracy measurements. Human labels and a separate evaluation set are required before reporting precision, recall, or F1.
