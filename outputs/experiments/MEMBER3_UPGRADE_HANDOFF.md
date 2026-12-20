# Bàn giao nâng cấp thuật toán · Member 3

**Full Linear + Interaction đứng #1/15 cấu hình** trên 406 user Test khóa của Snapshot 2 ở cả hai chỉ số @20. Recall@20 tăng từ **0,54680 lên 0,60837** và NDCG@20 từ **0,23584 lên 0,24986** so với LightGCN gốc.

**Câu hỏi nghiên cứu #3.** So với CF-only cùng họ Linear + Interaction, thêm Lexicon Aspect và TF-IDF/SVD Content tăng **+0,01821 NDCG@20**, paired bootstrap CI 95% **`[+0,00635; +0,03001]`**. CI nằm hoàn toàn trên 0 cho đối chứng cùng họ này.

## Các mốc qua ba pha

| Mô hình | Val R@10 | Val NDCG@10 | Val R@20 | Val NDCG@20 | Test R@10 | Test NDCG@10 | Test R@20 | Test NDCG@20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularity | 0,30442 | 0,15450 | 0,50619 | 0,20571 | 0,24384 | 0,11166 | 0,41872 | 0,15565 |
| PPR | 0,37522 | 0,19310 | 0,55398 | 0,23765 | 0,26601 | 0,12618 | 0,47783 | 0,17948 |
| LightGCN gốc (30 epoch) | 0,34572 | 0,18586 | 0,53097 | 0,23258 | 0,36946 | 0,19145 | 0,54680 | 0,23584 |
| LightGCN + Lexicon gốc | 0,35575 | 0,18994 | 0,53215 | 0,23441 | 0,37521 | 0,19457 | 0,54680 | 0,23761 |
| LightGCN + DeBERTa gốc | 0,34808 | 0,18745 | 0,53392 | 0,23422 | 0,35304 | 0,18430 | 0,54187 | 0,23183 |
| RecencyPopularity | 0,33097 | 0,19025 | 0,49204 | 0,23131 | 0,24138 | 0,10193 | 0,41626 | 0,14628 |
| EASE^R | 0,42478 | 0,26306 | 0,59469 | 0,30578 | 0,34975 | 0,17270 | 0,53695 | 0,21949 |
| RP3β | 0,44425 | 0,26899 | 0,61593 | 0,31185 | 0,35468 | 0,17151 | 0,58867 | 0,23032 |
| LightGCN BPR+neg (10 epoch) | 0,38407 | 0,20420 | 0,56342 | 0,24930 | 0,37685 | 0,19486 | 0,56076 | 0,24131 |
| LightGCN BPR+neg + TF-IDF/SVD late fusion | 0,39410 | 0,23044 | 0,56460 | 0,27322 | 0,37521 | 0,18753 | 0,53941 | 0,22883 |
| Content-LightGCN | 0,38643 | 0,20815 | 0,56814 | 0,25390 | 0,37438 | 0,19462 | 0,54269 | 0,23746 |
| RP3Beta + TF-IDF/SVD late fusion | 0,43540 | 0,26721 | 0,62301 | 0,31401 | 0,37685 | 0,17779 | 0,58128 | 0,22924 |
| CF-only Linear + Interaction | 0,44248 | 0,26617 | 0,61416 | 0,30939 | 0,36453 | 0,17449 | 0,59113 | 0,23165 |
| CF-only LightGBM | 0,43894 | 0,27253 | 0,62124 | 0,31846 | 0,36700 | 0,19208 | 0,57143 | 0,24388 |
| Full Linear + Interaction (Locked Winner) | 0,44248 | 0,27674 | 0,61593 | 0,32036 | 0,38177 | 0,19331 | 0,60837 | 0,24986 |

Validation có 565 user. Các cấu hình reranker ở cột Validation dùng dự đoán ngoài fold. Bảng và các khoảng tin cậy được trích từ [final_metrics.json](phase3_fusion_and_final/final_metrics.json).

### Paired bootstrap trên Test

CI percentile 95% từ 2.000 lần lấy mẫu lại theo user, ghép các seed tương ứng.

| Mô hình | Đối chứng | Δ NDCG@20 | CI 95% |
|---|---|---:|---:|
| Full Linear + Interaction (Locked Winner) | LightGCN gốc (30 epoch) | +0,01402 | [−0,00513; +0,03361] |
| Full Linear + Interaction (Locked Winner) | RP3β | +0,01954 | [+0,00842; +0,03087] |
| Full Linear + Interaction (Locked Winner) | CF-only Linear + Interaction | +0,01821 | [+0,00635; +0,03001] |
| Full Linear + Interaction (Locked Winner) | CF-only LightGBM | +0,00598 | [−0,01106; +0,02252] |
| LightGCN BPR+neg + TF-IDF/SVD late fusion | LightGCN BPR+neg (10 epoch) | −0,01249 | [−0,02504; +0,00031] |

CI của Full so với LightGCN gốc vẫn chứa 0. Ở nhóm game ≤50 cạnh dương, Full đạt **0,05416** NDCG@20 so với **0,12960** của LightGCN gốc. Đây là giới hạn khi chuyển từ cửa sổ Validation 2024 sang Test 2025. Kết quả theo nhóm cho thấy độ nhạy theo thời gian.

## Bản đồ tài liệu và mã nguồn

| Pha | Báo cáo và dữ liệu kết quả | Mã chạy và module |
|---|---|---|
| 1 · CF | [Báo cáo](phase1_cf_upgrade/report.md), [metrics](phase1_cf_upgrade/metrics.json), [cấu hình](phase1_cf_upgrade/config.json) | [Benchmark](../../scripts/run_phase1_cf_experiments.py), [Weighted History](../../src/models/weighted_history.py), [EASE/RP3β](../../src/models/shallow_cf.py), [LightGCN v2](../../src/models/lightgcn_v2.py), [unit test](../../tests/test_phase1_models.py) |
| 2 · Opinion / Content | [Báo cáo](phase2_opinion_upgrade/report.md), [metrics](phase2_opinion_upgrade/metrics.json), [đối chứng MiniLM](phase2_opinion_upgrade/minilm_validation/report.md) | [Bổ sung LightGCN](../../scripts/run_phase2_lightgcn_check.py), [Benchmark](../../scripts/run_phase2_opinion_experiments.py), [biểu diễn review](../../src/models/opinion_representation.py), [ánh xạ term](../../src/models/opinion_semantic_mapping.py), [fusion Validation](../../src/models/opinion_validation.py), [unit test](../../tests/test_phase2_opinion.py) |
| 3 · Rerank / Test | [Validation](phase3_fusion_and_final/validation_report.md), [báo cáo Test](phase3_fusion_and_final/final_benchmark_report.md), [khóa](phase3_fusion_and_final/locked_config.json), [metrics cuối](phase3_fusion_and_final/final_metrics.json), [hạng từng user](phase3_fusion_and_final/final_per_user_ranks.json) | [Validation CLI](../../scripts/run_phase3_validation.py), [Test CLI](../../scripts/run_phase3_final_test.py), [benchmark chốt](../../scripts/phase3_final_benchmark.py), [reranker](../../src/models/fusion_reranker.py), [Content-LightGCN](../../src/models/content_lightgcn.py), [unit test](../../tests/test_phase3_fusion.py) |

### Notebook Kaggle và artifact trung gian

- [Pha 1 Validation](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase1-cf-validation-3b3298c/output) · `phase1_cf_upgrade.zip`.
- [Bổ sung LightGCN](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-2-lightgcn-supplement/output) · `lightgcn_supplement.zip`.
- [Pha 2 TF-IDF/SVD](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-2-opinion-validation/output) và [Pha 2 MiniLM](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-2-minilm-validation/output) · mỗi notebook có `phase2_opinion_upgrade.zip`, gồm CSV theo candidate và ranks Validation.
- [Pha 3 Validation](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-3-fusion-validation/output) · `phase3_validation.zip`, gồm `per_user_ranks.json` và bảng fit `validation_training_features.pt`.
- [Lượt Test duy nhất](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-snapshot2-final-test-840a0610/output) · `snapshot2_final_test.zip`. [Dataset đầu vào riêng tư](https://www.kaggle.com/datasets/minhhuyen3012nguyen/web-mining-snapshot2-final-inputs-9757833502) chứa `final_input_bundle.bin` (ZIP), gồm `_final_reference/` và bảng fit đã xác minh.

Notebook và các gói đầu vào Kaggle có quyền truy cập riêng tư. Member 3 có thể cấp quyền theo tài khoản nhóm. Các file cần đọc và kiểm chứng kết quả cuối đều có trên nhánh GitHub. CSV theo candidate, ranks trung gian và bảng tensor fit được giữ ở Kaggle để giảm kích thước repo.

## Tái lập và kiểm chứng

Chạy từ root repo. Dùng Python 3.13, PyTorch CPU 2.11 và LightGBM 4.6 cho đối chiếu với Kaggle. Phần [provenance](phase3_fusion_and_final/final_benchmark_report.md#provenance) ghi cả phiên bản thư viện và phần cứng.

```bash
python -m pip install -r requirements-graph.txt
python -m pip install lightgbm==4.6.0 numpy==2.1.3 scipy==1.16.3 scikit-learn==1.6.1
python -m unittest discover -s tests
```

**92/92 unit test pass.** Có thể tái lập Validation trong worktree riêng theo các commit ghi trong từng báo cáo. Các lệnh sau dành cho shell Git Bash hoặc Kaggle đã có mã và dữ liệu Snapshot 2:

```bash
git worktree add --detach ../member3-validation-repro 3b3298cef564acc9f3301841cfe871b065538c2f
cd ../member3-validation-repro
python -B scripts/run_phase1_cf_experiments.py
git switch --detach 0bfac65f460aad29d42183dfaacfcfb869bb13c7
python -B scripts/run_phase2_lightgcn_check.py --source-commit e090f383cdbdf81b254139f2160da73643feea98
python -B scripts/run_phase2_opinion_experiments.py --source-commit 0bfac65f460aad29d42183dfaacfcfb869bb13c7
git switch --detach 51493fc4bf7535a1f035b704db910c4a864f8208
python -B scripts/run_phase3_validation.py --source-commit 51493fc4bf7535a1f035b704db910c4a864f8208
```

Lượt đối chứng MiniLM dùng commit `7e58b40834de23dd6accaee5537e894d539c0201`. Trong một worktree riêng với metrics Pha 1 và kết quả bổ sung LightGCN đúng cặp SHA-256, thêm `--download-minilm` vào lệnh Pha 2 và cập nhật `--source-commit` tương ứng. Chạy với phiên bản thư viện ghi trong notebook. Runtime và hash file báo cáo tạo lại có thể khác bản lưu.

**Xác minh lượt Test đã ghi.** So SHA-256 dưới đây với manifest và khóa trong nhánh. Đối chiếu [metrics](phase3_fusion_and_final/final_metrics.json) cùng [ranks](phase3_fusion_and_final/final_per_user_ranks.json) để kiểm chứng mà không cần mở Test lần nữa. Cả năm baseline gốc khớp từng user rank với JSON đã ghi trên `origin/main` tại `3ba083f9751c85ac0e9be6495527d6145acb02f7`.

| Thành phần | SHA-256 |
|---|---|
| [Snapshot manifest](../steam_history_reserve_handoff_20261209/snapshot_manifest.json) | `1ff46e1461fa1f9c1e0a72b3c6905b12ef760738fb40324a7ad55e9f2339a3a5` |
| [Split manifest](../steam_history_reserve_handoff_20261209/split_manifest.json) | `e209c89b0c8391953f38674414edbd6d7012a903b7fdc2985a58f6463a376d3e` |
| [Evaluation manifest](../evaluation_v2_reserve_20261211/evaluation_manifest.json) | `5ff5d2f7166c2d7067e3213f813deb0b8f7ff0aa20f5f75597f619a0b1de2809` |
| [Khóa](phase3_fusion_and_final/locked_config.json) | `840a0610bc77d35009035ebfc3173c33e0553aff1d26b864121601a4893e5175` |

Ba reranker và các scaler fit từ 565 user Validation, dùng đặc trưng trước 2024-01-01 UTC. Sau khi fit xong, pipeline mới mở Test, dựng feature từ refit trước 2025-01-01 UTC và chấm đúng một lượt. Text mới loại toàn bộ review target. Ba seed cố định là 2026, 2027 và 2028.

Lệnh dưới đây ghi lại cách lượt Test đã được chạy. Gói đầu vào của notebook có bảng fit và `_final_reference` nguyên gốc. Mốc chấm Test đã có trong nhánh. Runner sẽ từ chối chấm lại ở thư mục này.

```bash
python -B scripts/run_phase3_final_test.py --approved-lock-sha256 840a0610bc77d35009035ebfc3173c33e0553aff1d26b864121601a4893e5175 \
  --reference-dir _final_reference --source-commit 8ac40e50de9a54b52ac6e73b1a987314687a6fe6
```

## Việc cần xem theo vai trò

- **Member 1 · Báo cáo và slide.** Dùng [bảng Validation/Test](phase3_fusion_and_final/final_benchmark_report.md), [paired bootstrap](phase3_fusion_and_final/final_benchmark_report.md#paired-bootstrap-trên-test) và [hệ số chuẩn hóa](phase3_fusion_and_final/final_benchmark_report.md#hệ-số-thực-tế-của-full-linear--interaction) để cập nhật LaTeX và slide.
- **Member 2 · Lead và audit.** Diff với origin/main trống ở evaluator, thư mục Snapshot 2 và evaluation v2. Xem hash manifest và đối chiếu hạng từng user ở trên.
- **Member 4 · Opinion mining.** Trên Validation, Content phủ 97,28% cặp, Lexicon phủ 83,94%. Spearman trung vị với item-only của tín hiệu Content tốt nhất giảm từ mốc 0,8174 xuống khoảng 0,181. Semantic mapping DeBERTa vẫn là nút thắt, TF-IDF chỉ cứu 10/2.136 term unmatched. Xem [phân tích Pha 2](phase2_opinion_upgrade/report.md#semantic-mapping-deberta).
