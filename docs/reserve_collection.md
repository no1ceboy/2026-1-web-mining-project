# Dữ liệu dự phòng sau bàn giao

Ngày 09/12/2026, chủ phần thu thập yêu cầu đưa bản hiện tại lên nhánh
`member1/data-collection`, sau đó crawl thêm để có dữ liệu dự phòng.

Đợt đã hoàn tất lúc **18:26 ngày 09/12 (UTC+7)**: thêm 500 profile / 846 HTTP
attempts, tăng 131 user hợp lệ và 875 review. Một snapshot dự phòng cuối cùng
được công bố tại `outputs/steam_history_reserve_handoff_20261209/` (1.347 user /
9.782 review). Xem [báo cáo kết thúc](../reports/data_collection_reserve_20261209.md).
Không còn tiến trình crawl; không tự mở thêm ngân sách.

## Phạm vi và điều kiện dừng

- Bản bàn giao hiện tại vẫn là `outputs/steam_history_team_handoff_20261209/`:
  1.216 user, 8.907 review, 100 game. Không ghi đè hoặc đổi hashes.
- Đợt mới là `steam_history_reserve_v1`, nối tiếp đúng frame/priority đã đăng ký,
  bỏ qua các profile đã xử lý; không crawl lại từ đầu hoặc chọn user theo text yield.
- Thêm tối đa **500 profile** hoặc **1.500 HTTP attempts**, tùy giới hạn nào tới
  trước; dừng muộn nhất **10/12/2026 18:00 UTC+7 = 11:00 UTC**.
- Mốc đầu: 3.633 profile / 7.590 attempts. Trần tích lũy: 4.133 / 9.090.
  Đây là ngân sách bổ sung được đăng ký mới, không sửa số liệu acquisition cũ.
- Giữ nguyên 100 game, cutoff, rule >=3 positive training games, seed priority,
  text eligibility, request interval 2 giây và giới hạn mỗi profile.
- Policy `fixed-profile-budget-v1`: giữ toàn bộ user đủ điều kiện trong prefix;
  số review, số target, coverage opinion và điểm model không điều khiển dừng.
  Các mục tiêu 1.000/~10.000 trong config là tham chiếu kế hoạch nhóm, không phải
  điều kiện dừng đợt dự phòng. Giữ cả provenance của sampling policy cha.
- Không chạy lại controller joint-goal cũ; không vượt denial, budgets hoặc deadline.

## Vận hành

`scripts/run_reserve_collection.py --prepare-only` sao chép checkpoint đã dừng
sang thư mục live mới và đăng ký state DPAPI riêng, không gửi HTTP. Sau khi đã
push nhánh mới, chạy script không có `--prepare-only`. Mỗi batch tối đa 100
profile, có khóa một writer và yêu cầu Windows giữ máy thức khi tiến trình chạy.
Nguồn thiếu/chặn, lỗi integrity hoặc hết ngân sách được ghi thành trạng thái dừng.
Không có tự động commit/push checkpoint đang ghi.

```powershell
python scripts/run_reserve_collection.py --config configs/steam_history_sampling_reserve_v1.json --prepare-only
python scripts/run_reserve_collection.py --config configs/steam_history_sampling_reserve_v1.json --batch-size 100
Get-Content outputs/steam_history_reserve_v1/reserve_progress.json
```

Live data nằm trong `outputs/steam_history_reserve_v1/`, bị Git ignore vì có raw
source chưa xử lý privacy. Các batch được build, redact, kiểm tra hashes/leakage
và shared loader trước khi lưu tại
`%LOCALAPPDATA%/WebMining/history_snapshots/steam_history_reserve_v1/`.
Chỉ chọn một snapshot public cuối cùng cần thiết nếu bàn giao thêm trên Git;
không commit cả chuỗi batch trung gian, private HTML, DPAPI, logs debug hoặc môi trường.

Snapshot dự phòng có cả prefix đã bàn giao. **Không cộng hoặc concatenate hai
snapshot**; đối chiếu review_id/user_id và lineage trước khi chọn bản mới. Muốn
thay benchmark cần source checks và quyết định mới của evaluation owner, trước
final test. Bản này cũng không tự khắc phục được text ngắn hay thiếu aspect labels.

## Phạm vi nhánh

Nhánh xuất phát từ main mới nhất. Giữ một handoff đầy đủ với raw public,
train/refit/opinion views, manifests, hashes, request provenance và báo cáo.
Bỏ năm snapshot full_v2 trung gian, inventory audit lịch sử lớn và hai file
progress trùng kết quả; chúng vẫn tồn tại trên main và trong Git history.
Giữ code kiểm tra cần cho tái lập và source evidence cuối cùng. Không thêm
model weights, metric thử mới hoặc artifact kiểm thử tạm.
