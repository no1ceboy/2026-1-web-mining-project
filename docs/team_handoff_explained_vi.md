# Bài toán, dữ liệu và các việc còn lại

Đối tượng tài liệu: bản `outputs/steam_history_team_handoff_20261209/`, gồm
1.216 user, 8.907 review, 100 game. Luồng crawl đã đóng theo yêu cầu chủ phần thu
thập; các kiểm tra dưới đây không mở lại collection và không thay đổi bản nguồn.
Sau bản kiểm tra này, chủ phần thu thập đã yêu cầu thêm một
[đợt dự phòng có ngân sách cố định](reserve_collection.md), bắt đầu sau khi push
nhánh riêng. Đợt đó có state/version riêng và không ghi đè bản được mô tả ở đây.

## 1. Bài toán thực sự là gì?

Với một user đã có lịch sử review, hãy xếp hạng những game họ chưa từng review,
để game họ đánh giá tích cực trong giai đoạn sau xuất hiện gần đầu danh sách.
Đây là bài toán recommendation warm-start trong catalogue 100 game, không phải
dự đoán toàn bộ game trên Steam, lịch sử mua/chơi thật hay user hoàn toàn mới.

Nhóm so sánh Popularity, Personalized PageRank và LightGCN. Sau khi opinion mining
được kiểm chứng, nhóm kiểm tra thêm LightGCN kết hợp điểm opinion. Kết quả không
cải thiện vẫn là một kết quả nghiên cứu hợp lệ. Information retrieval không nằm
trong phạm vi đã thống nhất.

Mỗi cạnh graph là một cặp user–game có recommendation tích cực trong lịch sử hợp
lệ. Review tiêu cực được giữ để phân tích ý kiến và loại game đã review khỏi tập
ứng viên. Không có review nghĩa là chưa biết phản hồi, không phải không thích.

Nhánh opinion mining xác định các khía cạnh được khen/chê, giữ đoạn bằng chứng,
đánh giá extractor bằng nhãn người và tạo đặc trưng cho recommendation. Vote
`Recommended` của cả review không phải sentiment của từng khía cạnh. Phân tích
lời phàn nàn mô tả điều reviewer nói, không chứng minh nguyên nhân hành vi.

## 2. File nào dùng vào việc gì?

| File | Số dòng | Dùng để làm gì |
|---|---:|---|
| discovered_reviews.jsonl | 15.299 | Quan sát trước lọc cohort, đã che định danh trong text khi công bố; dùng audit acquisition |
| cohort_reviews.jsonl | 8.907 | Review trong khung nghiên cứu của cohort; chứa nhiều giai đoạn, không đưa nguyên file vào train |
| train_reviews.jsonl | 6.492 | Lịch sử trước 01/01/2024 để huấn luyện và đánh giá validation; có 6.213 cạnh positive |
| refit_reviews.jsonl | 7.919 | Lịch sử trước 01/01/2025 để refit trước test; có 7.486 cạnh positive |
| validation_targets.jsonl | 513 | Một positive target warm/unseen hợp lệ mỗi user trong giai đoạn validation |
| test_targets.jsonl | 366 | Một positive target warm/unseen hợp lệ mỗi user trong giai đoạn test |
| seen_items_before_validation/test.jsonl | 1.216 mỗi file | Loại game đã review, kể cả negative và review trước năm 2020 |
| opinion_train_candidates.jsonl | 1.308 | Text English đủ điều kiện và khả dụng trước validation cutoff; chưa phải gold labels |
| opinion_refit_candidates.jsonl | 1.704 | Text đủ điều kiện trước test cutoff; không cộng số dòng này với file train vì có overlap hợp lệ |
| review_quality.jsonl | 8.907 | Flag độ dài, rỗng, ngôn ngữ và eligibility; không phải nhãn spam |
| split_manifest.json | JSON | Cohort, quy tắc thời gian, targets/candidates và hashes |
| sampling_manifest.json / sampling_requests.jsonl | JSON / JSONL | Cấu hình acquisition thật, trạng thái profile, thời gian và request evidence |
| snapshot_manifest.json | JSON | Định danh snapshot, commit build, hashes và nguồn gốc |

Tất cả JSONL dùng UTF-8, mỗi dòng một JSON object. Dùng shared loader tại
`src/webmining/evaluation.py` để lấy graph/targets/candidates thống nhất.

## 3. Các trường quan trọng phải hiểu đúng

| Trường | Kiểu / ý nghĩa |
|---|---|
| review_id | String định danh review; không thay bằng số thứ tự |
| user_id | SHA-256 hex của account ID, dùng nhất quán giữa các file; đây là pseudonym, không phải cam kết ẩn danh tuyệt đối |
| item_id / item_title | Steam app ID dạng string / tên game |
| source_feedback | Vote recommendation gốc dạng Boolean |
| positive_interaction | Chuẩn hóa cùng vote; chỉ `true` tạo cạnh graph |
| timestamp / timestamp_updated | Epoch UTC cho thời điểm tạo/sửa; đọc cùng precision và bounds |
| timestamp_precision | `second` cho tương tác seed được API xác nhận; `day` là proxy ngày từ UI |
| event_time_lower_utc | Bound dưới thời điểm tạo để loại vùng biên không chắc chắn |
| available_after_utc | Bound khả dụng của tương tác/nhãn hiện có |
| text_available_after_utc | Bound riêng của text nếu có; timestamp chính xác của tương tác không tự làm text khả dụng sớm |
| text_available_for_cutoff | Trường ở history view; text chưa khả dụng được che đi, không dùng cho opinion |
| text / title | Nội dung; title review thường rỗng ở nguồn profile này. item_title là tên game riêng |
| language | Detector output hoặc unknown; short text thường không được chạy detector, unknown không đồng nghĩa ngoại ngữ |
| helpful_votes | Có thể null vì nguồn listing chưa parse được; null không phải 0 |
| source_url / source_method | Platform root / phương pháp quan sát; account URL chỉ có ở công cụ riêng ngoài Git |
| crawl_time_utc / edit_time_status | Thời gian quan sát và nguồn chứng cứ về chỉnh sửa; không phải version history của Steam |

Train trước 01/01/2024; validation trong năm 2024; test từ 01/01/2025 đến trước
21/11/2026; khung quan sát bắt đầu 01/01/2020. Ngày UI dùng bound -14h/+38h theo
protocol. Không đổi cutoff theo điểm model. Đây là bài toán retrospective có
horizon dài, không phải dự đoán phiên chơi kế tiếp theo thời gian thực.

## 4. Đã tự hoàn thành kiểm tra gì?

- Hash toàn bộ file được bảo vệ khớp; không sửa JSON/JSONL hoặc human CSV.
- 19 nhóm kiểm tra độc lập PASS: dựng lại cohort từ train/source; đối chiếu từng
  field; dựng lại train/refit, masks và target đầu tiên warm/unseen; kiểm tra đủ
  text opinion cho từng cutoff.
- 332 text trong history train được che đúng vì nhãn/tương tác khả dụng nhưng
  bound của text chưa qua cutoff. Đây là bảo vệ chống leakage, không phải mất dữ liệu.
- Shared loader đọc đúng cả hai split; chạy preflight graph không huấn luyện model
  hoặc xem thêm Recall/NDCG trên test.
- 20/20 source sample gốc khớp trang review hiện tại về identity/game/vote/ngày/text.
  Vì 20 mẫu gốc đều positive, đã kiểm tra thêm 10 mẫu: 5 negative, 1 rỗng, 1 đã sửa,
  1 API seed, 1 ngoại ngữ và 1 text lặp. Cả 10 khớp nguồn hiện tại.
- Viết bản acquisition report sẵn để nhóm đưa vào báo cáo; chuẩn bị freeze
  proposal, bảng công việc và form human review riêng trên máy thu thập.

Đây là kết quả kiểm tra máy, không phải nhãn người. Trang nguồn hiện tại khớp
không chứng minh mọi phiên bản text/nhãn trong quá khứ giống hệt hiện tại.

## 5. Dữ liệu có vấn đề gì?

Không thấy lỗi cấu trúc/đối chiếu nguồn trong các kiểm tra đã chạy. Có các hạn chế
thực tế cần giữ trong báo cáo:

1. 6.849/8.907 review (76,9%) dưới 20 từ; median 6 từ; 48 dòng rỗng. Chúng vẫn có
   vote hợp lệ cho graph nhưng phần lớn không đủ để phân tích khía cạnh.
2. Chỉ 577/1.216 user (47,5%) có text opinion train đủ điều kiện. Trong các user
   được đánh giá, coverage text là 234/513 ở validation và 190/366 ở test. Có text
   cũng chưa bảo đảm extractor tìm được aspect. Hybrid phải fallback khi thiếu O.
3. Có 258 nhóm text chuẩn hóa lặp, 1.418 occurrence dư. Không đồng nhất chúng với
   duplicate review hoặc spam. Không tự xóa các cạnh chỉ vì cùng câu “Good”.
4. Vote tích cực chiếm 93,7%; có 563 review negative, trong đó chỉ 116 text negative
   vote đủ điều kiện trước validation cutoff. Đây là cohort có điều kiện, không
   phải ước lượng positive rate toàn Steam. Negative vote cũng không phải gold
   negative sentiment cho mọi aspect.
5. 7.170 bản ghi chỉ có precision ngày. Thiếu edit date trên UI là một giả định
   nguồn; các bounds giảm rủi ro nhưng không phục hồi được version history cũ.
6. Catalogue chỉ có 100 game; sample ưu tiên reviewer có seed positive English
   trong train và profile truy cập được. Không suy rộng cho Steam/cold-start.
7. Acquisition dùng đợt mở rộng đã được phép trước đó: 7.590 collection requests,
   cao hơn template gốc 6.000. Giữ nguyên lineage; không gắn nhãn một full_v1 run.

## 6. Lượng dữ liệu có đủ tốt cho project không?

**Có, đủ để triển khai và đánh giá project môn học theo phạm vi nhóm đã chốt.**
Đây là nhận định theo nhiệm vụ và coverage thực tế, không phải một ngưỡng thống
kê phổ quát hay bảo đảm LightGCN sẽ thắng PPR.

Graph có 1.216 user, 99 warm game trong train, 6.213 cạnh positive, một component,
median 4 positive training games/user. Có 513/366 người đánh giá, ứng viên 72–97,
target trải trên 91/89 game; không chỉ là demo vài người hoặc một game.
LightGCN học embedding từ user–item graph nên số cạnh train và cấu trúc graph mới
là input thực sự, không phải 15.299 raw rows.
[Nguồn mô hình](https://arxiv.org/abs/2002.02126).

Không đủ để tuyên bố hiệu quả công nghiệp/toàn Steam hoặc một mức tăng rất nhỏ
là chắc chắn. Minh họa dưới giả định Bernoulli độc lập ở hit probability 0,5:
Wilson 95% half-width khoảng 4,3/5,1 điểm phần trăm cho n=513/366. Đây không phải
Recall đo được, không phải power cho chênh lệch hai model hay bảo đảm suy rộng
dân số. So sánh model cần paired uncertainty trên cùng user và matched seeds.
[Công thức NIST](https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm).

Điều kiện text hiện tại: ít nhất 20 token đếm bằng khoảng trắng; `langdetect`
nhận diện tiếng Anh với score thô >= 0,90; text khả dụng trước 01/01/2024 theo
`text_available_after_utc` (hoặc `available_after_utc` nếu không có bound riêng).
Review phải thuộc cohort và khung quan sát. Score detector không phải xác suất
đúng đã hiệu chuẩn. Không yêu cầu vote positive; review negative cũng có thể vào
tập này. Điều kiện không tự xác nhận text có aspect, có ý nghĩa hay là nhãn gold.
577 user nghĩa là mỗi người có ít nhất một trong 1.308 review đạt điều kiện;
639 user còn lại vẫn được giữ cho graph. Không hạ ngưỡng chỉ để tăng coverage.

1.308 text train đủ cho phát triển extractor và chọn một tập gán nhãn hợp lý theo
kế hoạch 50 development / khoảng 200 evaluation reviews. Cần nhãn người, nhóm
review trùng nội dung giữa dev/eval phải được xử lý trong thiết kế annotation,
và giữ phần evaluation độc lập trước khi tuning. Với dữ liệu này, nên ưu tiên
kiểm chứng và thí nghiệm, không mở lại crawl để đuổi số review.

## 7. Con người cụ thể còn phải làm gì?

### Chủ phần thu thập: source check 20 review

Mở file riêng `%LOCALAPPDATA%/WebMining/private_sampling/team_handoff_human_review_20261209.html`.
Mỗi card có nguồn public, text lưu/quan sát cạnh nhau, ngày UTC dễ đọc và kết quả
máy. Đọc 20 card, tự chọn game/vote/date/text pass–fail–uncertain, ngôn ngữ, nội
dung có ý nghĩa và evidence fidelity; thêm lý do khi fail/uncertain. Source có
thể pass dù review chỉ nói “Good”: meaningful=no không tự làm source sai.

Nhấn Download completed CSV. Chép nội dung CSV đã tải vào
`outputs/steam_history_team_handoff_20261209/source_spotcheck_template.csv`, chỉ
cập nhật phần human. Không sửa JSON/JSONL/manifests, không upload HTML riêng.
Form không tự chọn đáp án hoặc giả chữ ký người. Không cần điền mọi template của
các batch cũ. Đây không thay cho gán nhãn aspect/sentiment độc lập.

### Người phụ trách đánh giá: chốt/freeze

Đọc `outputs/handoff_readiness_20261209/freeze_proposal.json` và mẫu acceptance
đi kèm. Kiểm tra human CSV, chấp nhận hoặc yêu cầu sửa các giả định về thời gian,
phạm vi cohort, provenance/budget và tiêu chí gốc 500/100/100. Ghi người duyệt,
thời gian, quyết định và lý do. Mình đã chuẩn bị đầy đủ hashes và views cho việc này.

**Nút thắt metadata cần xử lý lúc đăng ký evaluation:** protected sampling audit
vẫn giữ `planning_gate_passed=false` của ngưỡng mở rộng 1.500/500/500. Không sửa
ngầm flag/hashes nguồn. Người phụ trách tạo version manifest evaluation mới theo
kế hoạch gốc đã duyệt và chỉ định nó cho mọi model. Trình chạy hiện tại cần
`--pilot-smoke` cho development trên source này; không gọi output smoke là kết
quả final. Proposal là nội dung review-ready, chưa phải phê duyệt thay người khác.

### Các bước thuộc phần còn lại của nhóm

- Opinion owner điều phối 50 development labels, khoảng 200 evaluation labels,
  40–50 review được người thứ hai gán nhãn độc lập; đo extractor/evidence errors.
- Recommendation owner chạy các model trên cùng bản đã được duyệt, ba seed
  LightGCN, so plain/hybrid bằng cùng user và seed, kiểm tra alpha=0 và fallback.
- Evaluation owner giữ chung users/targets/candidates/ties, chọn tham số trên
  validation và chốt protocol trước final test. Nhóm hoàn thiện báo cáo/slides.

Các artifact đang có: `outputs/handoff_readiness_20261209/`,
`outputs/source_verification_20261209/`, `outputs/source_risk_verification_20261209/`
và `reports/data_acquisition_team_handoff.md`.
