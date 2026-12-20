# Snapshot 2 · Benchmark Test chốt cuối

Một lượt chấm trên 406 user Test và 37,225 cặp candidate. Cột Validation lấy từ các artifact đã duyệt trên 565 user.

| Mô hình | Val R@10 | Val NDCG@10 | Val R@20 | Val NDCG@20 | Test R@10 | Test NDCG@10 | Test R@20 | Test NDCG@20 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularity | 0.30442 | 0.15450 | 0.50619 | 0.20571 | 0.24384 | 0.11166 | 0.41872 | 0.15565 |
| PPR | 0.37522 | 0.19310 | 0.55398 | 0.23765 | 0.26601 | 0.12618 | 0.47783 | 0.17948 |
| LightGCN original | 0.34572 | 0.18586 | 0.53097 | 0.23258 | 0.36946 | 0.19145 | 0.54680 | 0.23584 |
| LightGCN + Lexicon v0 | 0.35575 | 0.18994 | 0.53215 | 0.23441 | 0.37521 | 0.19457 | 0.54680 | 0.23761 |
| LightGCN + DeBERTa v0 | 0.34808 | 0.18745 | 0.53392 | 0.23422 | 0.35304 | 0.18430 | 0.54187 | 0.23183 |
| RecencyPopularity | 0.33097 | 0.19025 | 0.49204 | 0.23131 | 0.24138 | 0.10193 | 0.41626 | 0.14628 |
| EASE^R | 0.42478 | 0.26306 | 0.59469 | 0.30578 | 0.34975 | 0.17270 | 0.53695 | 0.21949 |
| RP3Beta | 0.44425 | 0.26899 | 0.61593 | 0.31185 | 0.35468 | 0.17151 | 0.58867 | 0.23032 |
| LightGCN BPR+neg | 0.38407 | 0.20420 | 0.56342 | 0.24930 | 0.37685 | 0.19486 | 0.56076 | 0.24131 |
| LightGCN BPR+neg + TF-IDF/SVD late fusion | 0.39410 | 0.23044 | 0.56460 | 0.27322 | 0.37521 | 0.18753 | 0.53941 | 0.22883 |
| Content-LightGCN | 0.38643 | 0.20815 | 0.56814 | 0.25390 | 0.37438 | 0.19462 | 0.54269 | 0.23746 |
| RP3Beta + TF-IDF/SVD late fusion | 0.43540 | 0.26721 | 0.62301 | 0.31401 | 0.37685 | 0.17779 | 0.58128 | 0.22924 |
| CF-only Linear + Interaction | 0.44248 | 0.26617 | 0.61416 | 0.30939 | 0.36453 | 0.17449 | 0.59113 | 0.23165 |
| CF-only LightGBM | 0.43894 | 0.27253 | 0.62124 | 0.31846 | 0.36700 | 0.19208 | 0.57143 | 0.24388 |
| Full Linear + Interaction | 0.44248 | 0.27674 | 0.61593 | 0.32036 | 0.38177 | 0.19331 | 0.60837 | 0.24986 |

Các dòng Lexicon v0 và DeBERTa v0 tái lập benchmark thăm dò từ các score đã lưu trên main. Những score này dùng giao thức text lịch sử của v0. Các feature văn bản Pha 2–3 yêu cầu trường khả dụng text tường minh và có cutoff riêng.

RP3β late fusion dùng SVD 16 chiều và α = 0,1 trên Test, theo lựa chọn xuất hiện ở ba trong năm fold Validation (hai fold dùng α = 0,2). Cột Validation của dòng này là kết quả out-of-fold đã lưu. LightGCN late fusion dùng 32 chiều và α = 0,3, nhất quán ở cả năm fold.

## Paired bootstrap trên Test

Khoảng tin cậy 95% percentile từ 2.000 lần lấy mẫu lại theo user, ghép seed khi có seed.

| Mô hình | Đối chứng | Δ Recall@10 và CI | Δ NDCG@10 và CI | Δ Recall@20 và CI | Δ NDCG@20 và CI |
|---|---|---:|---:|---:|---:|
| Full Linear + Interaction | LightGCN original | +0.01232 [-0.02874, +0.05419] | +0.00185 [-0.01924, +0.02304] | +0.06158 [+0.01970, +0.10509] | +0.01402 [-0.00513, +0.03361] |
| Full Linear + Interaction | RP3Beta | +0.02709 [-0.00985, +0.06158] | +0.02180 [+0.00731, +0.03565] | +0.01970 [-0.01232, +0.05172] | +0.01954 [+0.00842, +0.03087] |
| Full Linear + Interaction | CF-only Linear + Interaction | +0.01724 [-0.01232, +0.04680] | +0.01882 [+0.00521, +0.03241] | +0.01724 [-0.01232, +0.04680] | +0.01821 [+0.00635, +0.03001] |
| Full Linear + Interaction | CF-only LightGBM | +0.01478 [-0.02463, +0.05172] | +0.00123 [-0.01819, +0.01900] | +0.03695 [+0.00000, +0.07635] | +0.00598 [-0.01106, +0.02252] |
| LightGCN BPR+neg + TF-IDF/SVD late fusion | LightGCN BPR+neg | -0.00164 [-0.02545, +0.02135] | -0.00733 [-0.02099, +0.00588] | -0.02135 [-0.04598, +0.00246] | -0.01249 [-0.02504, +0.00031] |

## Test theo số cạnh dương của game target trong đồ thị refit

| Mô hình | ≤50 R@20 | ≤50 NDCG@20 | 51–100 R@20 | 51–100 NDCG@20 | >100 R@20 | >100 NDCG@20 |
|---|---:|---:|---:|---:|---:|---:|
| Popularity | 0.00000 | 0.00000 | 0.01149 | 0.00273 | 0.94915 | 0.35433 |
| PPR | 0.01818 | 0.00465 | 0.13218 | 0.03317 | 0.96045 | 0.37763 |
| LightGCN original | 0.38788 | 0.12960 | 0.52299 | 0.21564 | 0.61959 | 0.28871 |
| RP3Beta | 0.16364 | 0.05862 | 0.44828 | 0.16078 | 0.85876 | 0.35204 |
| EASE^R | 0.09091 | 0.02787 | 0.45977 | 0.16282 | 0.75141 | 0.33474 |
| LightGCN BPR+neg + TF-IDF/SVD late fusion | 0.35758 | 0.11934 | 0.51149 | 0.21927 | 0.62335 | 0.27224 |
| CF-only LightGBM | 0.21818 | 0.06938 | 0.50000 | 0.20457 | 0.75141 | 0.33674 |
| Full Linear + Interaction | 0.16364 | 0.05416 | 0.52299 | 0.19863 | 0.83051 | 0.36103 |

Số user từng nhóm  <=50 có 55 user, 51-100 có 174 user, >100 có 177 user.

## Hệ số thực tế của Full Linear + Interaction

Hệ số lấy từ mô hình fit một lần trên đủ 565 user Validation. Các tích tương tác dùng giá trị đã chuẩn hóa của từng thành phần.

| Feature | Hệ số |
|---|---:|
| lightgcn_bpr_neg | +0.3471579 |
| rp3beta | +0.2905020 |
| item_review_support | -0.1768863 |
| log_recency_pop | +0.1652216 |
| ease | +0.1578698 |
| lightgcn_bpr_neg × log_alltime_pop | -0.0933517 |
| log_alltime_pop | +0.0756804 |
| content_pos_minus_neg × log_alltime_pop | +0.0737194 |
| content_pos_minus_neg | +0.0656163 |
| content_sim_pos | +0.0628589 |
| rp3beta × log_alltime_pop | -0.0377867 |
| content_sim_neg | -0.0271455 |
| aspect_residual_score | -0.0169547 |
| item_aspect_quality | -0.0096960 |
| aspect_cosine_sim | +0.0084910 |
| user_train_neg_count | -0.0000000 |
| has_own_opinion | -0.0000000 |
| user_train_pos_count | -0.0000000 |

## Độ phủ và Spearman trên Test

Một user có độ phủ nếu ít nhất một cặp có điểm. Spearman tính trong từng user trên các cặp có điểm, bỏ dãy hằng, rồi lấy trung vị. Item-only dùng điểm chất lượng cộng đồng từ hồ sơ Lexicon v0 refit. Content negative bằng 0 khi user chưa có phản hồi tiêu cực.

| Feature | User có điểm | Cặp có điểm | Spearman trung vị (số user dùng được) |
|---|---:|---:|---:|
| content_sim_pos | 406/406 (100.00%) | 36848/37225 (98.99%) | 0.24961 (406) |
| content_sim_neg | 406/406 (100.00%) | 37144/37225 (99.78%) | 0.14048 (90) |
| content_pos_minus_neg | 406/406 (100.00%) | 36848/37225 (98.99%) | 0.24776 (406) |
| aspect_cosine_sim | 406/406 (100.00%) | 33988/37225 (91.30%) | 0.37889 (406) |
| aspect_residual_score | 406/406 (100.00%) | 33988/37225 (91.30%) | 0.23366 (406) |

## Đối chiếu benchmark gốc và nguồn dữ liệu

Kết quả đối chiếu metrics, seed và hạng của từng user với JSON trên main **khớp toàn bộ**.

| Đối chứng | Metrics | Từng seed | Hạng từng user |
|---|---|---|---|
| Popularity | Khớp | Khớp | Khớp |
| PPR | Khớp | Khớp | Khớp |
| LightGCN original | Khớp | Khớp | Khớp |
| LightGCN + Lexicon v0 | Khớp | Khớp | Khớp |
| LightGCN + DeBERTa v0 | Khớp | Khớp | Khớp |

Đồ thị refit có 8,688 phản hồi với thời điểm tương tác và khả dụng trước cutoff, bao gồm 565 phản hồi Validation đã trở thành lịch sử theo giao thức Snapshot 2. Số review target của Test trong lịch sử đồ thị là 0. Pipeline loại cả 971 ID target của hai cửa sổ khỏi hồ sơ văn bản và dùng 1,857 review có mốc khả dụng text tường minh.

Cả ba reranker và global scaler được fit từ artifact Validation trước khi mở đối tượng Test. CF-only LightGBM dùng cấu hình Validation đã lưu với percentile theo user, depth 3, 96 vòng và tắt PPR. CF-only Linear + Interaction dùng z-score, L2 0,3 và tắt PPR. Full dùng khóa đã duyệt.

## Provenance

- Commit chạy benchmark **8ac40e50de9a54b52ac6e73b1a987314687a6fe6**. Commit Validation **51493fc4bf7535a1f035b704db910c4a864f8208**.
- Commit benchmark gốc trên origin/main **3ba083f9751c85ac0e9be6495527d6145acb02f7**.
- SHA-256 khóa **840a0610bc77d35009035ebfc3173c33e0553aff1d26b864121601a4893e5175**.
- SHA-256 snapshot manifest **1ff46e1461fa1f9c1e0a72b3c6905b12ef760738fb40324a7ad55e9f2339a3a5**.
- SHA-256 split manifest **e209c89b0c8391953f38674414edbd6d7012a903b7fdc2985a58f6463a376d3e**.
- SHA-256 evaluation manifest **5ff5d2f7166c2d7067e3213f813deb0b8f7ff0aa20f5f75597f619a0b1de2809**.
- Seeds [2026, 2027, 2028]. Cutoff Validation 2024-01-01T00:00:00Z. Cutoff refit Test 2025-01-01T00:00:00Z.
- Python 3.13.18. Linux-6.18.55+-x86_64-with-glibc2.39. torch 2.11.0+cpu, numpy 2.1.3, scipy 1.16.3, scikit-learn 1.6.1, lightgbm 4.6.0.
- CPU Intel(R) Xeon(R) CPU @ 2.20GHz, 4 logical CPU, 1 thread PyTorch.
- Runtime 164.67 giây, trong đó fit reranker Validation 15.18 giây.
- [Metrics, chi tiết hash và scaler](final_metrics.json).
- [Hạng theo user, nhóm phổ biến và seed](final_per_user_ranks.json).
- [Cấu hình đã duyệt](locked_config.json).
