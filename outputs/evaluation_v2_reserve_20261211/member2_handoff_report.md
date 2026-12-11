# Member 2 Handoff Report — Snapshot 2 (`steam_history_reserve_v1`)

**Evaluation version:** `eval_steam_history_reserve_handoff_20261209_v1`  
**Status:** `provisional_team_plan_pending_human_source_check_and_owner_signoff`  
**Source snapshot:** `outputs/steam_history_reserve_handoff_20261209` (`steam_history_reserve_v1`)  
**Generated:** 2026-12-11 UTC+7 (`2026-12-11T06:12:33Z`)  
**Owner:** Member 2 / Project Lead (Nguyễn Ngọc Minh)

> **Decision & Verification Scope:** Per evaluation-owner decision on Dec 11, the team benchmark uses **Snapshot 2** (`outputs/steam_history_reserve_handoff_20261209/`, 1,347 users / 9,782 reviews) rather than Snapshot 1 (`outputs/steam_history_team_handoff_20261209/`). **Do not combine or concatenate the two snapshots.** All 19 automated semantic/leakage checks, privacy scans, shared-loader checks, and the original team numerical gate pass on Snapshot 2. Thirty automated live public-page comparisons verified the 3,633-profile parent prefix; no separate 30-page live rerun was performed for the 131 additional reserve users, and the 20-row human source spot-check (`source_spotcheck_template.csv`) remains `0/20` pending tonight's manual check.

---

## 1. Dataset Funnel (Collection to Evaluation)

| Stage | Count | Notes |
| --- | ---: | --- |
| Seed users discovered | 26,701 | Pre-cutoff API seed discovery across 100-game catalogue |
| Profiles attempted | 4,133 | 8,436 HTTP attempts (`3,960` complete, `121` truncated page limit, `52` unavailable) |
| Discovered in-catalog reviews | 17,070 | Across 4,055 users |
| Excluded: incomplete profile | 95 users | — |
| Excluded: `< 3` positive training games | 2,613 users | Train-defined cohort threshold |
| **Selected cohort users** | **1,347** | All with `>= 3` positive training games; **100** observed games |
| **Selected cohort reviews** | **9,782** | `9,187` positive (`93.9%`) / `595` negative (`6.1%`) |
| Validation history (`train_reviews.jsonl`) | 7,140 reviews | `6,846` unique positive edges, `99` warm items, `1` connected component |
| **Validation target users** | **565** | Candidate counts `72–96` (mean `92.3522`), cutoff `2024-01-01T00:00:00Z` |
| Test refit history (`refit_reviews.jsonl`) | 8,688 reviews | `8,234` unique positive edges, `100` warm items, `1` connected component |
| **Test target users** | **406** | Candidate counts `72–97` (mean `91.6872`), cutoff `2025-01-01T00:00:00Z` |
| Opinion candidates — Validation (`opinion_train_candidates.jsonl`) | 1,423 | `632` unique users (`46.9%`), `1,300` pos / `123` neg, `< 2024-01-01T00:00:00Z` |
| Opinion candidates — Test (`opinion_refit_candidates.jsonl`) | 1,847 | `696` unique users (`51.7%`), `1,664` pos / `183` neg, `< 2025-01-01T00:00:00Z` |

Original team numerical gate (`>= 500` cohort users, `>= 100` validation targets, `>= 100` test targets, `> 20` candidates per user): **PASSED** (`1,347 / 565 / 406`, min candidates `72`).

---

## 2. Cleaning Audit Findings & Documented Decisions

Independent audit output: `outputs/evaluation_v2_reserve_20261211/text_quality_audit.json` and `outputs/evaluation_v2_reserve_20261211/text_quality_audit.md`.

### Structural checks (0 defects)
- Duplicate `review_id`: **0** (`9,782` unique IDs across `9,782` rows)
- Repeated `(user_id, item_id)` pairs: **0**
- Conflicting feedback pairs: **0**
- Source vs. normalized feedback disagreements: **0**
- `review_quality.jsonl` ID coverage & cutoff flags consistent: **True** (both `opinion_train_candidates.jsonl` and `opinion_refit_candidates.jsonl`)
- Target leakage into opinion exports: **0** (`0` validation or test targets in `opinion_train_candidates.jsonl`; `0` test targets in `opinion_refit_candidates.jsonl` — 2024 validation targets in `opinion_refit_candidates.jsonl` are permitted pre-test history before `2025-01-01T00:00:00Z`)

### Text-quality screening signals & retention policy
- **Blank texts:** `68` rows (`0.7%`) — **retained** in graph history & seen-item masks; excluded from opinion text extraction.
- **Short texts (`< 20` whitespace tokens):** `7,540` rows (`77.1%`, median `6.0` tokens, 90th percentile `49` tokens) — **retained** in graph history & seen-item masks; excluded from opinion text extraction.
- **Negative reviews:** `595` rows (`6.1%`) — **retained** in `seen_items_before_*` masks and excluded from positive graph edges; eligible for opinion extraction when text/language/cutoff rules pass (`123` val / `183` test opinion candidates are negative).
- **Non-English / unknown-language reviews:** `7,571` `unknown` (mostly short text), `64` non-English (`de: 17`, `ru: 10`, `es: 6`, `tr: 6`, `pt: 5`, etc.), `2,147` `english` — **retained** in graph interactions; only `english` (`langdetect >= 0.90`) enters opinion candidate views.
- **Repeated normalized texts:** `279` groups / `1,635` excess rows, led by organic short phrases (`"Good"` × 152, `"Yes"` × 116, `"Fun"` × 98, `"Good game"` × 93, `"nice"` × 50, `"e"` × 45, `"GG"` × 31, `"ye."` × 25, `"great game"` × 23, `"Good Game."` × 22). **Retained** — independent users posting identical short phrases is not a duplicate interaction.
- **Templated / promotional-signal flags:** `10` `"Originally posted by author"` markers, `11` `Introduction`/`Conclusion` headings, `28` promotional-phrase matches — **retained** as screening flags pending human inspection (do not auto-delete as spam).
- **Timestamp & edit status:** `7,914` `day`-precision / `1,868` `second`-precision; `8,507` `not_shown_assumed_unedited` / `1,275` `shown_on_public_page`.

---

## 3. Frozen Input Paths, Hashes & Shared Schema

All source files remain byte-for-byte untouched in `outputs/steam_history_reserve_handoff_20261209/`.
- **Evaluation manifest:** `outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json` (`evaluation_manifest_sha256`: `efe8ac41cadca4035537c9daad8dc0ad1fce7577516941e00e1e1398d6fab439`)
- **Snapshot manifest SHA-256:** `1ff46e1461fa1f9c1e0a72b3c6905b12ef760738fb40324a7ad55e9f2339a3a5`
- **Split manifest SHA-256:** `e209c89b0c8391953f38674414edbd6d7012a903b7fdc2985a58f6463a376d3e`
- **Cutoffs (UTC):** `observation_start = 2020-01-01T00:00:00Z`, `validation_cutoff = 2024-01-01T00:00:00Z`, `test_cutoff = 2025-01-01T00:00:00Z`, `observation_end = 2026-11-21T00:00:00Z`
- **Shared ID types:** `review_id` (`str`), hashed `user_id` (`str`), `item_id` (`str` everywhere, including opinion outputs). Missing `O(u,i)` means fallback to LightGCN, never `0.0`.

| Artifact | Path (`outputs/steam_history_reserve_handoff_20261209/...`) | SHA-256 |
| --- | --- | --- |
| `train_reviews.jsonl` | `outputs/steam_history_reserve_handoff_20261209/train_reviews.jsonl` | `4dc069460be828d65d928e1648ff72d1ada209e5279daf25cceda3a4f984bf87` |
| `validation_targets.jsonl` | `outputs/steam_history_reserve_handoff_20261209/validation_targets.jsonl` | `05449b4eae7559a40b65a24bda12fe1ae16631cf2cbc6f6ff222eb34ba0ac717` |
| `seen_items_before_validation.jsonl` | `outputs/steam_history_reserve_handoff_20261209/seen_items_before_validation.jsonl` | `bac652e4f6ab55781b886854bd095a9f40b690e9e155e4b498fed752c5105911` |
| `refit_reviews.jsonl` | `outputs/steam_history_reserve_handoff_20261209/refit_reviews.jsonl` | `860a6f3141af1e1715dbb004d4ba1a7677a5dfb8bba56e4e1cc6be40b1049f31` |
| `test_targets.jsonl` | `outputs/steam_history_reserve_handoff_20261209/test_targets.jsonl` | `07c936844156133ebad30c1349497de6f12426bfced6db1fcee4b88c61b70ecb` |
| `seen_items_before_test.jsonl` | `outputs/steam_history_reserve_handoff_20261209/seen_items_before_test.jsonl` | `4a56bff86fe4b8a07e9240b2d6b4a4863511219d13490e59e33ee6d032d0dc9f` |
| `opinion_train_candidates.jsonl` | `outputs/steam_history_reserve_handoff_20261209/opinion_train_candidates.jsonl` | `807b3c5c4918c1d63c65158c606b130af66b93c41812562a52e7fac2d8ab7071` |
| `opinion_refit_candidates.jsonl` | `outputs/steam_history_reserve_handoff_20261209/opinion_refit_candidates.jsonl` | `0fe36cb8216da7119a64638f29817753fb506062f829bb5511af4aea9feb721c` |

### Commands for Member 3 (Recommendation)
```powershell
python scripts/run_graph_models.py `
  --dataset-dir outputs/steam_history_reserve_handoff_20261209 `
  --evaluation-manifest outputs/evaluation_v2_reserve_20261211/evaluation_manifest.json `
  --output-dir outputs/evaluation_v2_reserve_20261211/graph_models `
  --per-user-output outputs/evaluation_v2_reserve_20261211/graph_models_per_user.json
```

### Commands for Member 4 (Opinion Mining — Validation & Test Cutoffs)
> **Note:** `scripts/opinion_extract.py` defaults to `--max-reviews 500`. Always pass `--max-reviews 2500` so all `1,423` validation and `1,847` test candidates are processed without truncation.

```powershell
# 1. Validation-cutoff extraction & O(u,i) profiles (1,423 reviews)
python scripts/opinion_extract.py `
  --input outputs/steam_history_reserve_handoff_20261209/opinion_train_candidates.jsonl `
  --output outputs/evaluation_v2_reserve_20261211/opinion_extraction_train.jsonl `
  --max-reviews 2500

python scripts/opinion_profiles.py `
  --split validation `
  --dataset-dir outputs/steam_history_reserve_handoff_20261209 `
  --reviews outputs/steam_history_reserve_handoff_20261209/opinion_train_candidates.jsonl `
  --extraction outputs/evaluation_v2_reserve_20261211/opinion_extraction_train.jsonl `
  --out-dir outputs/evaluation_v2_reserve_20261211/opinion_profiles

# 2. Test-cutoff extraction & O(u,i) profiles (1,847 reviews)
python scripts/opinion_extract.py `
  --input outputs/steam_history_reserve_handoff_20261209/opinion_refit_candidates.jsonl `
  --output outputs/evaluation_v2_reserve_20261211/opinion_extraction_refit.jsonl `
  --max-reviews 2500

python scripts/opinion_profiles.py `
  --split test `
  --dataset-dir outputs/steam_history_reserve_handoff_20261209 `
  --reviews outputs/steam_history_reserve_handoff_20261209/opinion_refit_candidates.jsonl `
  --extraction outputs/evaluation_v2_reserve_20261211/opinion_extraction_refit.jsonl `
  --out-dir outputs/evaluation_v2_reserve_20261211/opinion_profiles
```

---

## 4. Measured Popularity Baseline Results

Recorded in `outputs/evaluation_v2_reserve_20261211/popularity_baseline.json` (per-user ranks/metrics in `outputs/evaluation_v2_reserve_20261211/popularity_per_user.json`).
- **Status:** `provisional_team_plan_gate_passed`
- **Runtime:** `1.108518s` (Python 3.11.7, Windows 10, 4 logical CPUs)
- **Tie break:** score descending, then `item_id` ascending

| Split | Target users | Positive edges | Warm items | Candidate range (mean) | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Validation | 565 | 6,846 | 99 | 72–96 (`92.3522`) | `0.3044` (`0.304425`) | `0.1545` (`0.154501`) | `0.5062` (`0.506195`) | `0.2057` (`0.205713`) |
| Test | 406 | 8,234 | 100 | 72–97 (`91.6872`) | `0.2438` (`0.243842`) | `0.1117` (`0.111665`) | `0.4187` (`0.418719`) | `0.1556` (`0.155646`) |

---

## 5. Verification Status & Remaining Human Actions

- **Completed automated checks:** `verify_history_dataset.py` (`integrity_passed: true`), 19 semantic/leakage checks (`PASS`), privacy scan (`0` flagged files), shared-loader verification on both splits, and unit tests (`tests/test_evaluation_member2.py`).
- **Automated live-source check scope:** 30 live public-page checks were executed on the 3,633-profile parent prefix; no separate live-page rerun was performed for the 131 additional reserve users.
- **Pending human actions:**
  1. **Member 1:** Complete the 20-row human source spot-check (`outputs/steam_history_reserve_handoff_20261209/source_spotcheck_template.csv`, currently `0/20`) tonight.
  2. **Member 2 (Project Lead):** Record final owner acceptance after reviewing Member 1's spot-check outcomes.
  3. **Member 4 + Whole Team:** Complete human aspect annotations (50 dev + ~200 eval reviews) so extraction quality and LightGCN + Opinion can be evaluated.
