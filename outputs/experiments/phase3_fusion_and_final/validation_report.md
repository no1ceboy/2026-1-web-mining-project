# Pha 3 · Fusion trên Validation Snapshot 2

Chạy trên Kaggle CPU với 565 user và 52,179 cặp candidate. Năm fold theo user, seed 2026. LightGCN dùng seed 2026, 2027, 2028. Test khóa, chờ duyệt báo cáo.

## Kết quả Validation

| Mô hình | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |
|---|---:|---:|---:|---:|
| Popularity | 0.30442 | 0.15450 | 0.50619 | 0.20571 |
| PPR | 0.37522 | 0.19310 | 0.55398 | 0.23765 |
| LightGCN original | 0.34572 | 0.18586 | 0.53097 | 0.23258 |
| LightGCN BPR+neg | 0.38407 | 0.20420 | 0.56342 | 0.24930 |
| EASE^R | 0.42478 | 0.26306 | 0.59469 | 0.30578 |
| RP3Beta | 0.44425 | 0.26899 | 0.61593 | 0.31185 |
| LightGCN + TF-IDF/SVD late fusion | 0.39410 | 0.23044 | 0.56460 | 0.27322 |
| Content-LightGCN | 0.38643 | 0.20815 | 0.56814 | 0.25390 |
| linear/cf | 0.44779 | 0.26793 | 0.61593 | 0.31006 |
| linear/cf_aspect | 0.45133 | 0.27620 | 0.59646 | 0.31292 |
| linear/cf_content | 0.45133 | 0.27146 | 0.61416 | 0.31225 |
| linear/full | 0.45133 | 0.27952 | 0.60885 | 0.31903 |
| linear_interaction/cf | 0.44248 | 0.26617 | 0.61416 | 0.30939 |
| linear_interaction/cf_aspect | 0.44956 | 0.27253 | 0.60885 | 0.31281 |
| linear_interaction/cf_content | 0.44425 | 0.27544 | 0.61770 | 0.31886 |
| linear_interaction/full | 0.44248 | 0.27674 | 0.61593 | 0.32036 |
| gbdt/cf | 0.43894 | 0.27253 | 0.62124 | 0.31846 |
| gbdt/cf_aspect | 0.46018 | 0.27221 | 0.61947 | 0.31222 |
| gbdt/cf_content | 0.43717 | 0.27026 | 0.61062 | 0.31338 |
| gbdt/full | 0.44425 | 0.27142 | 0.61593 | 0.31402 |

Các fold 0 có 113 user, 1 có 113 user, 2 có 113 user, 3 có 113 user, 4 có 113 user. Mỗi lượt fit reranker trên 4 fold, xuất dự đoán cho fold giữ lại. Chọn cấu hình trên các phân hoạch con của 4 fold fit. GBDT chọn số vòng bằng các mốc 16/32/64/96, dừng xét sau hai mốc liên tiếp không cải thiện. Backend GBDT là lightgbm. Bản khóa chọn siêu tham số theo trung bình các kết quả CV bên trong trước khi refit đủ 565 user Validation.

Các rank feature được chuẩn hóa theo candidate của từng user. Các scalar được fit trung bình và độ lệch chuẩn từ các user train của từng lượt fit. Giá trị ranking thiếu được điền 0 sau chuẩn hóa và scalar thiếu được điền bằng trung bình train. Tổ hợp content dùng SVD 32 chiều và trừ 0,15 lần cosine từ game bị chê. Đối chứng late fusion giữ alpha 0,3 từ Pha 2.

## Paired bootstrap cho linear_interaction/full

Khoảng tin cậy percentile 95% với 2.000 lần lấy mẫu lại theo user. CI mô tả các dự đoán out-of-fold đã chọn trên Validation.

| Đối chứng | Δ NDCG@20 và CI 95% |
|---|---:|
| LightGCN original | +0.08778 [+0.06680, +0.10898] |
| RP3Beta | +0.00851 [-0.00226, +0.01957] |
| gbdt/cf | +0.00190 [-0.00819, +0.01220] |
| linear_interaction/cf | +0.01097 [+0.00222, +0.02042] |

## Content-LightGCN

Chiếu vector SVD đã chuẩn hóa vào item embedding tầng 0. Scale, dropout và L2 của riêng phép chiếu được chọn từ bốn fold còn lại. Bảng dưới đối chiếu trên ba seed khớp nhau.

| Đối chứng | Δ NDCG@20 và CI 95% |
|---|---:|
| LightGCN BPR+neg | +0.00460 [-0.00461, +0.01348] |
| LightGCN + TF-IDF/SVD late fusion | -0.01932 [-0.03339, -0.00658] |

## Nhóm độ phổ biến của game target

| Số cạnh dương | User | LightGCN gốc | BPR+neg | RP3β | CF-only | Reranker tốt nhất | Δ so với RP3β và CI 95% | Δ so với BPR+neg và CI 95% |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| ≤50 | 114 | 0.18216 | 0.15471 | 0.14934 | 0.14586 | 0.14093 | -0.00841 [-0.03451, +0.01805] | -0.01378 [-0.04612, +0.02151] |
| 51-100 | 179 | 0.23203 | 0.22405 | 0.21587 | 0.20731 | 0.22659 | +0.01072 [-0.00427, +0.02664] | +0.00254 [-0.02035, +0.02836] |
| >100 | 272 | 0.25407 | 0.30556 | 0.44312 | 0.46395 | 0.45727 | +0.01415 [-0.00223, +0.03068] | +0.15170 [+0.11833, +0.18389] |

## Hệ số có dấu của linear_interaction/full

Trung bình trên năm mô hình ngoài fold. Feature tùy chọn được tính 0 ở fold không sử dụng.

| Feature | Hệ số có dấu |
|---|---:|
| lightgcn_bpr_neg | +0.428698 |
| rp3beta | +0.303235 |
| log_recency_pop | +0.266845 |
| item_review_support | -0.189442 |
| lightgcn_bpr_neg × log_alltime_pop | -0.131612 |
| ease | +0.121136 |
| content_pos_minus_neg × log_alltime_pop | +0.088454 |
| content_sim_pos | +0.062677 |
| aspect_residual_score | -0.062360 |
| content_pos_minus_neg | +0.059214 |
| content_sim_neg | -0.047957 |
| aspect_cosine_sim | +0.046149 |
| rp3beta × log_alltime_pop | -0.043059 |
| item_aspect_quality | -0.017864 |
| ppr | +0.012223 |
| log_alltime_pop | +0.000448 |
| has_own_opinion | +0.000000 |
| user_train_neg_count | -0.000000 |
| user_train_pos_count | -0.000000 |

## Cấu hình khóa · linear_interaction/full

Chọn theo NDCG@20 Validation **0.32036**. Reranker tốt nhất chọn zscore ở 5 fold.

Khi được duyệt, script sẽ fit cấu hình reranker đã khóa từ bảng Validation có nhãn, sau đó mở Test và dựng lại feature theo refit trước 2025-01-01 UTC. Snapshot, manifest, seen mask, candidate sets và tie-break theo chuỗi item_id được kiểm tra bằng evaluator dùng chung.

- Source benchmark `51493fc4bf7535a1f035b704db910c4a864f8208`.
- SHA-256 evaluation manifest `5ff5d2f7166c2d7067e3213f813deb0b8f7ff0aa20f5f75597f619a0b1de2809`.
- [Cấu hình khóa và thứ tự feature](locked_config.json).
- [Metrics, grid, lựa chọn theo fold và subgroup](metrics.json).
- [Ranks và fold theo user](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-3-fusion-validation/output).
