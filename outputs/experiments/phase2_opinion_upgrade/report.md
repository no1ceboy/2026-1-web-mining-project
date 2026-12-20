# Pha 2 · Opinion Mining và biểu diễn review

Kết quả Validation Snapshot 2 trên Kaggle CPU, 565 user và 52,179 cặp candidate. Cutoff text là 2024-01-01 00:00 UTC. Thời gian chạy Pha 2: 130.4s. Test tiếp tục khóa đến hết Pha 3.

## Bổ sung Pha 1

BPR + negative reviews, 10 epoch, γ = 0,5 đạt NDCG@20 **0.24817** so với 0.24930 ở γ = 0. Chênh lệch và CI 95% là -0.00113 [-0.00698, +0.00486]. Cấu hình BPR dẫn đầu theo trung bình ba seed là **LightGCN v2 negatives**.

## Semantic mapping DeBERTa

Backend word and character TF-IDF. Ngưỡng 0.20 được chọn theo F1 đồng thuận review/aspect trên 50 review phát triển. Exact cue giữ ưu tiên và term khớp nhiều aspect bị bỏ qua. Nhãn tham chiếu là bản nháp AI chưa được người gán nhãn xác nhận.

| Ánh xạ | Term cứu thêm | Độ phủ term | F1 đồng thuận phát triển | Đồng thuận sentiment |
|---|---:|---:|---:|---:|
| Exact cue | 0 | 32.7% | 0.5862 | 25/34 |
| Sau semantic mapping | 4 | 34.6% | 0.5983 | 27/35 |

Trong nguồn raw đủ điều kiện trên Validation, cứu **10** trên 2,136 term unmatched. Độ phủ mapping tăng từ 20.85% lên **21.22%** trên 2,710 term từ 345 review.

| Aspect | Term đã ánh xạ | Term cứu thêm |
|---|---:|---:|
| audiovisual | 88 | 3 |
| cheating_moderation | 5 | 1 |
| developer_support | 17 | 2 |
| gameplay | 193 | 0 |
| matchmaking_ranking | 2 | 0 |
| modes_content | 69 | 0 |
| performance_stability | 30 | 0 |
| players_community | 20 | 0 |
| story_characters | 98 | 4 |
| value_monetization | 53 | 0 |

## Độ phủ và tương quan với item-only

Lịch sử có 1,506 review text hợp lệ trên 96 game. Bộ lọc dùng timestamp khả dụng nghiêm ngặt và danh sách loại trừ gồm 971 review target của hai cửa sổ. Nguồn lexicon được trích lại trên toàn bộ text hợp lệ, kể cả review ngắn. DeBERTa dùng term có sẵn trong lịch sử hợp lệ.

Một user được tính có điểm khi ít nhất một cặp candidate có điểm. Spearman dùng các cặp hữu hiệu của từng user và bỏ dãy hằng. Mốc chẩn đoán cũ là 0,8174. Số user có tương quan xuất hiện trong cột cuối vì giao của các cặp hữu hiệu có thể thay đổi theo tín hiệu.

| Biểu diễn | Tín hiệu | User có điểm | Cặp có điểm | Spearman trung vị (user) |
|---|---|---:|---:|---:|
| lexicon_net10 | aspect_cosine_sim | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.3375 (560) |
| lexicon_net10 | aspect_dot | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.4421 (560) |
| lexicon_net10 | aspect_residual_score | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.2299 (560) |
| lexicon_praise_complaint20 | aspect_cosine_sim | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.3162 (560) |
| lexicon_praise_complaint20 | aspect_dot | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.4186 (560) |
| lexicon_praise_complaint20 | aspect_residual_score | 560/565 (99.12%) | 43799/52179 (83.94%) | 0.1779 (560) |
| deberta_semantic_net10 | aspect_cosine_sim | 552/565 (97.70%) | 37405/52179 (71.69%) | 0.2154 (552) |
| deberta_semantic_net10 | aspect_dot | 552/565 (97.70%) | 37405/52179 (71.69%) | 0.2750 (552) |
| deberta_semantic_net10 | aspect_residual_score | 552/565 (97.70%) | 37405/52179 (71.69%) | 0.1636 (552) |
| deberta_semantic_praise_complaint20 | aspect_cosine_sim | 553/565 (97.88%) | 38018/52179 (72.86%) | 0.2372 (552) |
| deberta_semantic_praise_complaint20 | aspect_dot | 553/565 (97.88%) | 38018/52179 (72.86%) | 0.2906 (552) |
| deberta_semantic_praise_complaint20 | aspect_residual_score | 553/565 (97.88%) | 38018/52179 (72.86%) | 0.1640 (553) |
| content_16 | content_sim_pos | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1358 (565) |
| content_16 | content_sim_neg | 562/565 (99.47%) | 51669/52179 (99.02%) | 0.0979 (92) |
| content_16 | content_pos_minus_neg | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1340 (565) |
| content_32 | content_sim_pos | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1831 (565) |
| content_32 | content_sim_neg | 562/565 (99.47%) | 51669/52179 (99.02%) | 0.1213 (92) |
| content_32 | content_pos_minus_neg | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1807 (565) |
| content_64 | content_sim_pos | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1528 (565) |
| content_64 | content_sim_neg | 562/565 (99.47%) | 51669/52179 (99.02%) | 0.0897 (92) |
| content_64 | content_pos_minus_neg | 565/565 (100.00%) | 50761/52179 (97.28%) | 0.1516 (565) |

Profile net dùng chênh lệch tỷ lệ khen và chê qua 10 aspect, shrinkage k = 2. Bản 20 chiều giữ riêng hai tỷ lệ. Hồ sơ lịch sử dùng centroid có decay γ = 0,5 và trừ 0,15 centroid game bị chê. Điểm residual lấy cosine quy về [0, 1] trừ điểm chất lượng cộng đồng (trung bình net qua 10 aspect, quy về [0, 1]). Content dùng word TF-IDF 1–2 gram và SVD. Cosine âm bằng 0 nếu user chưa review tiêu cực.

## Fusion theo 5 fold user

Mỗi fold chọn alpha theo NDCG@20 trên bốn fold còn lại. Content chọn đồng thời số chiều với alpha. Điểm cosine với game bị chê đổi dấu khi ghép. Alpha bằng 0 giữ nguyên thứ hạng backbone. Các CI ghép cặp resample 2.000 lần theo user trên dự đoán ngoài fold và lấy trung bình trên seed cho LightGCN (2026, 2027, 2028). CI subgroup bỏ qua bước chọn lại alpha.

### RP3Beta

Backbone Validation NDCG@20 **0.31185**.

| Tín hiệu | NDCG@20 | Δ và CI 95% | Alpha theo fold |
|---|---:|---:|---|
| lexicon_net10/aspect_cosine_sim | 0.30952 | -0.00233 [-0.00534, +0.00060] | 0, 0, 0.1, 0.1, 0 |
| lexicon_net10/aspect_dot | 0.31099 | -0.00085 [-0.00333, +0.00156] | 0, 0, 0.1, 0, 0 |
| lexicon_net10/aspect_residual_score | 0.30923 | -0.00262 [-0.00551, +0.00021] | 0, 0, 0.1, 0.1, 0 |
| lexicon_praise_complaint20/aspect_cosine_sim | 0.30945 | -0.00240 [-0.00608, +0.00089] | 0, 0, 0.1, 0, 0.1 |
| lexicon_praise_complaint20/aspect_dot | 0.30974 | -0.00211 [-0.00617, +0.00190] | 0, 0, 0.1, 0, 0.1 |
| lexicon_praise_complaint20/aspect_residual_score | 0.30783 | -0.00402 [-0.00815, -0.00023] | 0, 0, 0.1, 0.1, 0.1 |
| deberta_semantic_net10/aspect_cosine_sim | 0.31185 | +0.00000 [+0.00000, +0.00000] | 0, 0, 0, 0, 0 |
| deberta_semantic_net10/aspect_dot | 0.31185 | +0.00000 [+0.00000, +0.00000] | 0, 0, 0, 0, 0 |
| deberta_semantic_net10/aspect_residual_score | 0.31185 | +0.00000 [+0.00000, +0.00000] | 0, 0, 0, 0, 0 |
| deberta_semantic_praise_complaint20/aspect_cosine_sim | 0.31185 | +0.00000 [+0.00000, +0.00000] | 0, 0, 0, 0, 0 |
| deberta_semantic_praise_complaint20/aspect_dot | 0.30920 | -0.00265 [-0.00594, +0.00040] | 0.1, 0, 0, 0.1, 0.1 |
| deberta_semantic_praise_complaint20/aspect_residual_score | 0.31185 | +0.00000 [+0.00000, +0.00000] | 0, 0, 0, 0, 0 |
| review_content/content_sim_pos | 0.31378 | +0.00193 [-0.00423, +0.00801] | 0.1, 0.1, 0.1, 0.2, 0.2 (16, 16, 16, 16, 16) |
| review_content/content_sim_neg | 0.31007 | -0.00177 [-0.00559, +0.00158] | 0.2, 0.2, 0.5, 0.3, 0.2 (16, 16, 16, 16, 16) |
| review_content/content_pos_minus_neg | 0.31401 | +0.00216 [-0.00377, +0.00816] | 0.1, 0.1, 0.1, 0.2, 0.2 (16, 16, 16, 16, 16) |

Chênh lệch NDCG@20 theo bậc dương của game target và CI 95%. >100 có 272 user, 51-100 có 179 user, <=50 có 114 user.

| Tín hiệu | ≤50 | 51–100 | >100 |
|---|---:|---:|---:|
| lexicon_net10/aspect_cosine_sim | +0.00014 [-0.00640, +0.00707] | +0.00066 [-0.00301, +0.00455] | -0.00534 [-0.01055, -0.00057] |
| lexicon_net10/aspect_dot | +0.00215 [-0.00455, +0.00931] | -0.00047 [-0.00359, +0.00193] | -0.00236 [-0.00650, +0.00147] |
| lexicon_net10/aspect_residual_score | -0.00043 [-0.00696, +0.00599] | +0.00035 [-0.00338, +0.00417] | -0.00548 [-0.01066, -0.00074] |
| lexicon_praise_complaint20/aspect_cosine_sim | -0.00044 [-0.00930, +0.00757] | -0.00239 [-0.00779, +0.00199] | -0.00322 [-0.00901, +0.00221] |
| lexicon_praise_complaint20/aspect_dot | +0.00300 [-0.00625, +0.01344] | -0.00638 [-0.01455, +0.00078] | -0.00144 [-0.00735, +0.00404] |
| lexicon_praise_complaint20/aspect_residual_score | -0.00044 [-0.00918, +0.00838] | -0.00617 [-0.01281, -0.00098] | -0.00410 [-0.01047, +0.00195] |
| deberta_semantic_net10/aspect_cosine_sim | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] |
| deberta_semantic_net10/aspect_dot | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] |
| deberta_semantic_net10/aspect_residual_score | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] |
| deberta_semantic_praise_complaint20/aspect_cosine_sim | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] |
| deberta_semantic_praise_complaint20/aspect_dot | -0.00247 [-0.00740, +0.00061] | -0.00532 [-0.01234, +0.00186] | -0.00096 [-0.00501, +0.00268] |
| deberta_semantic_praise_complaint20/aspect_residual_score | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] | +0.00000 [+0.00000, +0.00000] |
| review_content/content_sim_pos | +0.01391 [+0.00383, +0.02524] | -0.00239 [-0.01460, +0.00899] | -0.00025 [-0.00866, +0.00871] |
| review_content/content_sim_neg | +0.00214 [+0.00000, +0.00628] | -0.00600 [-0.01642, +0.00255] | -0.00063 [-0.00394, +0.00239] |
| review_content/content_pos_minus_neg | +0.01391 [+0.00383, +0.02524] | -0.00309 [-0.01536, +0.00829] | +0.00068 [-0.00735, +0.00966] |

### LightGCN v2 negatives

Backbone Validation NDCG@20 **0.24930**.

| Tín hiệu | NDCG@20 | Δ và CI 95% | Alpha theo fold |
|---|---:|---:|---|
| lexicon_net10/aspect_cosine_sim | 0.24727 | -0.00203 [-0.00463, +0.00024] | 0, 0, 0.1, 0, 0.1 |
| lexicon_net10/aspect_dot | 0.25245 | +0.00315 [-0.00141, +0.00743] | 0.1, 0.1, 0.1, 0.1, 0.1 |
| lexicon_net10/aspect_residual_score | 0.24904 | -0.00026 [-0.00337, +0.00267] | 0, 0.1, 0.1, 0.1, 0.1 |
| lexicon_praise_complaint20/aspect_cosine_sim | 0.25089 | +0.00159 [-0.00230, +0.00532] | 0.1, 0.1, 0.1, 0.1, 0.1 |
| lexicon_praise_complaint20/aspect_dot | 0.25440 | +0.00510 [+0.00032, +0.00996] | 0.1, 0.1, 0.1, 0.1, 0.1 |
| lexicon_praise_complaint20/aspect_residual_score | 0.25131 | +0.00201 [-0.00189, +0.00553] | 0.1, 0.1, 0.1, 0.1, 0.1 |
| deberta_semantic_net10/aspect_cosine_sim | 0.25046 | +0.00116 [-0.00431, +0.00637] | 0.1, 0.1, 0.2, 0.1, 0.1 |
| deberta_semantic_net10/aspect_dot | 0.25348 | +0.00418 [-0.00242, +0.01089] | 0.2, 0.2, 0.2, 0.1, 0.2 |
| deberta_semantic_net10/aspect_residual_score | 0.24706 | -0.00224 [-0.00763, +0.00303] | 0, 0.1, 0.2, 0.1, 0.2 |
| deberta_semantic_praise_complaint20/aspect_cosine_sim | 0.25486 | +0.00556 [+0.00050, +0.01076] | 0.1, 0.1, 0.1, 0.1, 0.1 |
| deberta_semantic_praise_complaint20/aspect_dot | 0.25370 | +0.00440 [-0.00440, +0.01293] | 0.2, 0.2, 0.2, 0.1, 0.3 |
| deberta_semantic_praise_complaint20/aspect_residual_score | 0.25348 | +0.00418 [-0.00159, +0.00991] | 0.1, 0.1, 0.1, 0.1, 0.2 |
| review_content/content_sim_pos | 0.27265 | +0.02335 [+0.00956, +0.03734] | 0.3, 0.3, 0.3, 0.3, 0.3 (32, 32, 32, 32, 32) |
| review_content/content_sim_neg | 0.25199 | +0.00269 [-0.00081, +0.00646] | 0.3, 0.3, 0.3, 0.3, 0.3 (32, 32, 16, 32, 32) |
| review_content/content_pos_minus_neg | 0.27322 | +0.02392 [+0.01030, +0.03787] | 0.3, 0.3, 0.3, 0.3, 0.3 (32, 32, 32, 32, 32) |

Chênh lệch NDCG@20 theo bậc dương của game target và CI 95%. >100 có 272 user, 51-100 có 179 user, <=50 có 114 user.

| Tín hiệu | ≤50 | 51–100 | >100 |
|---|---:|---:|---:|
| lexicon_net10/aspect_cosine_sim | -0.00423 [-0.01356, +0.00228] | -0.00252 [-0.00624, +0.00080] | -0.00080 [-0.00390, +0.00197] |
| lexicon_net10/aspect_dot | +0.00190 [-0.00869, +0.01115] | -0.00746 [-0.01438, -0.00084] | +0.01066 [+0.00417, +0.01729] |
| lexicon_net10/aspect_residual_score | +0.00150 [-0.00892, +0.01092] | -0.00471 [-0.00901, -0.00083] | +0.00193 [-0.00201, +0.00567] |
| lexicon_praise_complaint20/aspect_cosine_sim | +0.00421 [-0.00429, +0.01318] | -0.00888 [-0.01498, -0.00287] | +0.00738 [+0.00177, +0.01284] |
| lexicon_praise_complaint20/aspect_dot | +0.00302 [-0.00665, +0.01251] | -0.00894 [-0.01689, -0.00169] | +0.01520 [+0.00769, +0.02297] |
| lexicon_praise_complaint20/aspect_residual_score | +0.00481 [-0.00307, +0.01359] | -0.00835 [-0.01429, -0.00223] | +0.00766 [+0.00232, +0.01313] |
| deberta_semantic_net10/aspect_cosine_sim | +0.00283 [-0.00837, +0.01355] | -0.01055 [-0.02191, -0.00032] | +0.00817 [+0.00119, +0.01537] |
| deberta_semantic_net10/aspect_dot | +0.00066 [-0.01298, +0.01317] | -0.01356 [-0.02571, -0.00255] | +0.01733 [+0.00770, +0.02690] |
| deberta_semantic_net10/aspect_residual_score | -0.00293 [-0.01499, +0.00823] | -0.01346 [-0.02477, -0.00294] | +0.00544 [-0.00197, +0.01251] |
| deberta_semantic_praise_complaint20/aspect_cosine_sim | +0.00566 [-0.00365, +0.01507] | -0.00574 [-0.01463, +0.00345] | +0.01295 [+0.00521, +0.02093] |
| deberta_semantic_praise_complaint20/aspect_dot | +0.00409 [-0.01381, +0.02125] | -0.01798 [-0.03419, -0.00187] | +0.01925 [+0.00663, +0.03197] |
| deberta_semantic_praise_complaint20/aspect_residual_score | +0.00575 [-0.00680, +0.01773] | -0.00872 [-0.01929, +0.00173] | +0.01202 [+0.00340, +0.02068] |
| review_content/content_sim_pos | +0.04295 [+0.01709, +0.07001] | +0.01219 [-0.00502, +0.02992] | +0.02249 [-0.00069, +0.04535] |
| review_content/content_sim_neg | +0.00087 [-0.00577, +0.00777] | -0.00240 [-0.00806, +0.00253] | +0.00679 [+0.00126, +0.01345] |
| review_content/content_pos_minus_neg | +0.04349 [+0.01672, +0.07127] | +0.01282 [-0.00415, +0.03055] | +0.02303 [-0.00014, +0.04575] |

## Tái lập

- Source commit `0bfac65f460aad29d42183dfaacfcfb869bb13c7`.
- Evaluation manifest SHA-256 `5ff5d2f7166c2d7067e3213f813deb0b8f7ff0aa20f5f75597f619a0b1de2809`.
- Split manifest SHA-256 `e209c89b0c8391953f38674414edbd6d7012a903b7fdc2985a58f6463a376d3e`.
- [Metrics, SHA-256 đầu vào và kết quả theo fold](metrics.json).
- [Cấu hình](config.json), [ranks theo user](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-phase-2-opinion-validation/output) và [kiểm tra bổ sung LightGCN](lightgcn_supplement.json).

## Đối chiếu với MiniLM trên cùng Validation

Kaggle đã tải trọng số all-MiniLM-L6-v2 qua thư viện có sẵn. Bản Dense gộp embedding của các đoạn review theo game và tính cosine với centroid lịch sử. Chọn alpha theo cùng năm fold user, áp dụng cutoff và tập candidate y như lượt TF-IDF.

Các ngưỡng cosine MiniLM thử nghiệm không cải thiện F1 đồng thuận trên bản nháp AI của 50 review phát triển. Do đó, lượt MiniLM giữ exact cue với F1 0.5862 và độ phủ 20.85% trên 2.710 term Validation.

| Tín hiệu | User có điểm | Cặp candidate có điểm | Spearman item-only trung vị |
|---|---:|---:|---:|
| Nội dung MiniLM cosine dương | 100.00% | 97.28% | 0.1488 |
| DeBERTa exact cue net 10 | 97.70% | 71.69% | 0.1991 |
| DeBERTa exact cue khen/chê 20 | 97.88% | 72.86% | 0.2222 |

| Backbone | Tín hiệu | NDCG@20 | Δ và CI 95% |
|---|---|---:|---:|
| RP3Beta | TF-IDF/SVD lịch sử khen/chê | 0.31401 | +0.00216 [-0.00377, +0.00816] |
| RP3Beta | MiniLM Dense lịch sử khen/chê | 0.30913 | -0.00272 [-0.00646, +0.00071] |
| RP3Beta | MiniLM Dense lịch sử khen | 0.30912 | -0.00273 [-0.00647, +0.00068] |
| LightGCN v2 negatives | TF-IDF/SVD lịch sử khen/chê | 0.27322 | +0.02392 [+0.01030, +0.03787] |
| LightGCN v2 negatives | MiniLM Dense lịch sử khen/chê | 0.25152 | +0.00222 [-0.00200, +0.00647] |
| LightGCN v2 negatives | MiniLM Dense lịch sử khen | 0.25172 | +0.00242 [-0.00182, +0.00675] |

Chi tiết từng fold, nhóm độ phổ biến, mapping theo aspect và các bộ CSV nằm trong kết quả của lượt MiniLM. Test vẫn khóa.

- [Báo cáo MiniLM](minilm_validation/report.md)
- [Metrics MiniLM](minilm_validation/metrics.json)
