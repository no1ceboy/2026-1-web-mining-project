# Member 2 Handoff Report — Cleaning Audit, Evaluation Manifest & Popularity Baseline

**Evaluation version:** `eval_steam_history_team_handoff_20261209_v1`  
**Status:** `provisional_team_plan_pending_human_source_check_and_owner_signoff`  
**Source snapshot:** `outputs/steam_history_team_handoff_20261209` (`steam_history_full_v2`)  
**Generated:** 2026-12-09 UTC (2026-12-10 Asia/Bangkok)  
**Owner:** Member 2 / Project Lead (Nguyễn Ngọc Minh)

> **Important status note:** All 19 automated semantic checks, hash verifications, and original team numerical gates pass on this snapshot, and the Popularity baseline has been executed through the shared evaluator. However, this evaluation manifest remains **provisional** until (1) Member 1 completes the 20-row human source spot-check (`0/20` completed so far), and (2) Member 2 records formal owner sign-off in `outputs/handoff_readiness_20261209/evaluation_owner_acceptance.md` (and decides whether to retain this 1,216-user snapshot or adopt `member1/data-collection`'s 1,347-user reserve snapshot).

---

## 1. Dataset Funnel (Collection to Evaluation)

| Stage | Count | Notes |
| --- | ---: | --- |
| Seed users discovered | 26,701 | Pre-cutoff API seed discovery across 100-game catalogue |
| Profiles attempted | 3,633 | 7,590 HTTP attempts (`3,474` complete, `109` truncated page limit, `50` unavailable) |
| Discovered in-catalog reviews | 15,299 | Across 3,562 users |
| Excluded: incomplete profile | 88 users | — |
| Excluded: `< 3` positive training games | 2,258 users | Train-defined cohort threshold |
| **Selected cohort users** | **1,216** | All with `>= 3` positive training games; **100** observed games |
| **Selected cohort reviews** | **8,907** | `8,344` positive (`93.7%`) / `563` negative (`6.3%`) |
| Validation history (`train_reviews.jsonl`) | 6,492 reviews | `6,213` unique positive edges, `99` warm items, `1` connected component |
| **Validation target users** | **513** | Candidate counts `72–96` (mean `92.3411`), cutoff `2024-01-01T00:00:00Z` |
| Test refit history (`refit_reviews.jsonl`) | 7,919 reviews | `7,486` unique positive edges, `100` warm items, `1` connected component |
| **Test target users** | **366** | Candidate counts `72–97` (mean `91.7131`), cutoff `2025-01-01T00:00:00Z` |
| Opinion candidates — Validation (`opinion_train_candidates.jsonl`) | 1,308 | `577` unique users (`47.5%`), `1,192` pos / `116` neg, `< 2024-01-01T00:00:00Z` |
| Opinion candidates — Test (`opinion_refit_candidates.jsonl`) | 1,704 | `636` unique users (`52.3%`), `1,530` pos / `174` neg, `< 2025-01-01T00:00:00Z` |

Original team numerical gate (`>= 500` cohort users, `>= 100` validation targets, `>= 100` test targets, `> 20` candidates per user): **PASSED** (`1,216 / 513 / 366`, min candidates `72`).

---

## 2. Cleaning Audit Findings & Documented Decisions

Independent audit output: `outputs/evaluation_v1_20261210/text_quality_audit.json` and `outputs/evaluation_v1_20261210/text_quality_audit.md`.

### Structural checks (0 defects)
- Duplicate `review_id`: **0** (`8,907` unique IDs across `8,907` rows)
- Repeated `(user_id, item_id)` pairs: **0**
- Conflicting feedback pairs: **0**
- Source vs. normalized feedback disagreements: **0**
- `review_quality.jsonl` ID coverage & cutoff flags consistent: **True** (both `opinion_train_candidates.jsonl` and `opinion_refit_candidates.jsonl`)
- Target leakage into opinion exports: **0** (`0` validation or test targets in `opinion_train_candidates.jsonl`; `0` test targets in `opinion_refit_candidates.jsonl` — `91` rows in `opinion_refit_candidates.jsonl` are 2024 validation targets that are permitted pre-test history before `2025-01-01T00:00:00Z`)

### Text-quality screening signals & retention policy
- **Blank texts:** `48` rows (`0.5%`) — **retained** in graph history & seen-item masks; excluded from opinion text extraction.
- **Short texts (`< 20` whitespace tokens):** `6,849` rows (`76.9%`, median `6` tokens, 90th percentile `49` tokens) — **retained** in graph history & seen-item masks; excluded from opinion text extraction.
- **Negative reviews:** `563` rows (`6.3%`) — **retained** in `seen_items_before_*` masks and negative-excluded from graph edges; eligible for opinion extraction when text/language/cutoff rules pass (`116` val / `174` test opinion candidates are negative).
- **Non-English / unknown-language reviews:** `6,878` `unknown` (mostly short text), `61` non-English (`de: 17`, `ru: 10`, `es: 5`, `pt: 5`, `tr: 5`, etc.), `1,968` `english` — **retained** in graph interactions; only `english` (`langdetect >= 0.90`) enters opinion candidate views.
- **Repeated normalized texts:** `258` groups / `1,418` excess rows, led by organic short phrases (`"Good"` × 127, `"Yes"` × 103, `"Fun"` × 90, `"Good game"` × 79, `"nice"` × 48, `"e"` × 40, `"ye."` × 25, `"great game"` × 22, `"very good"` × 20) and copy-paste Steam award memes (`"I will leave the cat here, so that everybody who passes by can pet it and give it a thumbs up and awards..."` × 19). **Retained** — independent users posting identical short phrases is not a duplicate interaction.
- **Templated / promotional-signal flags:** `10` `"Originally posted by author"` markers, `11` `Introduction`/`Conclusion` headings, `27` promotional-phrase matches — **retained** as screening flags pending human inspection (do not auto-delete as spam).
- **Timestamp & edit status:** `7,170` `day`-precision / `1,737` `second`-precision; `7,722` `not_shown_assumed_unedited` / `1,185` `shown_on_public_page`.

---

## 3. Frozen Input Paths, Hashes & Shared Schema

All source files remain byte-for-byte untouched in `outputs/steam_history_team_handoff_20261209/`.
- **Evaluation manifest:** `outputs/evaluation_v1_20261210/evaluation_manifest.json` (`evaluation_manifest_sha256`: `960cd33aa352400903f31b59335fe9b13aa1ac4ec3d29028e5d5913c7891453f`)
- **Snapshot manifest SHA-256:** `0ffd989b1de51bc9f9583d735cb05881ad9f9fc2abaf45b6114f1d106e2d7fe5`
- **Split manifest SHA-256:** `96ccbe7e2b2ffc4cb1a79644fbabafdf0dbeb043af81d18212005edf7ca77e94`
- **Cutoffs (UTC):** `observation_start = 2020-01-01T00:00:00Z`, `validation_cutoff = 2024-01-01T00:00:00Z`, `test_cutoff = 2025-01-01T00:00:00Z`, `observation_end = 2026-11-21T00:00:00Z`
- **Shared ID types:** `review_id` (`str`), hashed `user_id` (`str`), `item_id` (`str` everywhere, including opinion outputs). Missing `O(u,i)` means fallback to LightGCN, never `0.0`.

| Artifact | Path (`outputs/steam_history_team_handoff_20261209/...`) | SHA-256 |
| --- | --- | --- |
| `train_reviews.jsonl` | `outputs/steam_history_team_handoff_20261209/train_reviews.jsonl` | `dc7d4fc6672618660b9869647c15341d683dbbffe4eff869e8434e4aa94b85e4` |
| `validation_targets.jsonl` | `outputs/steam_history_team_handoff_20261209/validation_targets.jsonl` | `cfb62c2a038888b8b731c43415ba0580d21e6b330cb690de86cc7eefd9324389` |
| `seen_items_before_validation.jsonl` | `outputs/steam_history_team_handoff_20261209/seen_items_before_validation.jsonl` | `199458c3d0e74470862a702a69d1185767abbf2a2cc8cd8263417bc0361cf24a` |
| `refit_reviews.jsonl` | `outputs/steam_history_team_handoff_20261209/refit_reviews.jsonl` | `25dbeeed210690d0d1a31200ecf7b000a57af8a22989c2706301fc0e046c0bfe` |
| `test_targets.jsonl` | `outputs/steam_history_team_handoff_20261209/test_targets.jsonl` | `48ed231e5fe2d8dd1f58c50839ee786640303bc7146e3a18f554358667f95e62` |
| `seen_items_before_test.jsonl` | `outputs/steam_history_team_handoff_20261209/seen_items_before_test.jsonl` | `f73428f8f009895bb1e3dcca804a2e1deac943ff2f776141e5549d39372cf4cf` |
| `opinion_train_candidates.jsonl` | `outputs/steam_history_team_handoff_20261209/opinion_train_candidates.jsonl` | `580a51ac8b2bebdbe7bd40b4f85f395b17e734ca265b4ead067e98b89d590d8b` |
| `opinion_refit_candidates.jsonl` | `outputs/steam_history_team_handoff_20261209/opinion_refit_candidates.jsonl` | `462b62b6e558155d063b33bf17f66ea2dbb5bd1b9b4a6d2731b6bddbc268a637` |

### Commands for Member 3 (Recommendation)
```powershell
python scripts/run_graph_models.py `
  --dataset-dir outputs/steam_history_team_handoff_20261209 `
  --evaluation-manifest outputs/evaluation_v1_20261210/evaluation_manifest.json `
  --output-dir outputs/evaluation_v1_20261210/graph_models `
  --per-user-output outputs/evaluation_v1_20261210/graph_models_per_user.json
```

### Commands for Member 4 (Opinion Mining — Validation & Test Cutoffs)
```powershell
# 1. Validation-cutoff extraction & O(u,i) profiles
python scripts/opinion_extract.py `
  --input outputs/steam_history_team_handoff_20261209/opinion_train_candidates.jsonl `
  --output outputs/evaluation_v1_20261210/opinion_extraction_train.jsonl `
  --max-reviews 2000

python scripts/opinion_profiles.py `
  --split validation `
  --dataset-dir outputs/steam_history_team_handoff_20261209 `
  --reviews outputs/steam_history_team_handoff_20261209/opinion_train_candidates.jsonl `
  --extraction outputs/evaluation_v1_20261210/opinion_extraction_train.jsonl `
  --out-dir outputs/evaluation_v1_20261210/opinion_profiles

# 2. Test-cutoff extraction & O(u,i) profiles
python scripts/opinion_extract.py `
  --input outputs/steam_history_team_handoff_20261209/opinion_refit_candidates.jsonl `
  --output outputs/evaluation_v1_20261210/opinion_extraction_refit.jsonl `
  --max-reviews 2000

python scripts/opinion_profiles.py `
  --split test `
  --dataset-dir outputs/steam_history_team_handoff_20261209 `
  --reviews outputs/steam_history_team_handoff_20261209/opinion_refit_candidates.jsonl `
  --extraction outputs/evaluation_v1_20261210/opinion_extraction_refit.jsonl `
  --out-dir outputs/evaluation_v1_20261210/opinion_profiles
```

---

## 4. Measured Popularity Baseline Results

Recorded in `outputs/evaluation_v1_20261210/popularity_baseline.json` (per-user ranks/metrics in `outputs/evaluation_v1_20261210/popularity_per_user.json`).
- **Status:** `provisional_team_plan_gate_passed`
- **Runtime:** `1.238532s` (Python 3.11.7, Windows 10, 4 logical CPUs)
- **Tie break:** score descending, then `item_id` ascending

| Split | Target users | Positive edges | Warm items | Candidate range (mean) | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Validation | 513 | 6,213 | 99 | 72–96 (`92.3411`) | `0.3041` (`0.304094`) | `0.1530` (`0.152972`) | `0.5088` (`0.508772`) | `0.2050` (`0.204970`) |
| Test | 366 | 7,486 | 100 | 72–97 (`91.7131`) | `0.2213` (`0.221311`) | `0.0986` (`0.098607`) | `0.3989` (`0.398907`) | `0.1439` (`0.143890`) |

---

## 5. Pending Human Actions Before Final Sign-Off

1. **Member 1 — 20-row human source spot-check (`0/20` completed):** Open `%LOCALAPPDATA%/WebMining/private_sampling/team_handoff_human_review_20261209.html`, inspect the 20 sampled reviews, and populate `source_spotcheck_template.csv` human outcome columns.
2. **Member 2 (Project Lead) — Final owner acceptance & snapshot choice:**
   - Decide whether to finalize this **1,216-user / 8,907-review** snapshot (`outputs/steam_history_team_handoff_20261209` on `main`) or switch to `member1/data-collection`'s **1,347-user / 9,782-review** reserve snapshot (`outputs/steam_history_reserve_handoff_20261209`).
   - After reviewing Member 1's spot-check outcomes, complete and sign `outputs/handoff_readiness_20261209/evaluation_owner_acceptance.md` (and update `evaluation_manifest.json` status from `provisional_...` to `approved_...`).
3. **Member 4 + Whole Team — Human aspect annotations (`0` gold labels committed):** Complete the 50-review development batch (`annotation_batch_v0.csv` + 15 overlap) and assign/label the ~200 held-out evaluation reviews (~50 per member + 40–50 independent overlap).
