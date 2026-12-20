"""Render the Phase 3 validation review from the experiment artifacts."""

from collections import Counter
from statistics import fmean

OBJECTIVE = "ndcg_at_20"


def interval(summary):
    row = summary["metrics"][OBJECTIVE]
    low, high = row["ci95_percentile"]
    return f"{row['mean_delta']:+.5f} [{low:+.5f}, {high:+.5f}]"


def render(metrics, locked):
    info = metrics["provenance"]
    best = metrics["best_reranker"]
    winner = metrics["winner"]
    winner_score = metrics["models"][winner][OBJECTIVE]
    lines = [
        "# Pha 3 · Fusion trên Validation Snapshot 2",
        "",
        f"Chạy trên Kaggle CPU với {info['users']} user và {info['candidate_pairs']:,} cặp candidate. "
        f"Năm fold theo user, seed {info['fold_seed']}. LightGCN dùng seed 2026, 2027, 2028. "
        "Test khóa, chờ duyệt báo cáo.",
        "",
        "## Kết quả Validation",
        "",
        "| Mô hình | Recall@10 | NDCG@10 | Recall@20 | NDCG@20 |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, values in metrics["models"].items():
        fields = ("recall_at_10", "ndcg_at_10", "recall_at_20", "ndcg_at_20")
        lines.append(f"| {name} | " + " | ".join(f"{values[field]:.5f}" for field in fields) + " |")

    folds = ", ".join(f"{fold} có {n} user" for fold, n in metrics["fold_users"].items())
    lines.extend([
        "",
        f"Các fold {folds}. Mỗi lượt fit reranker trên 4 fold, xuất dự đoán cho fold giữ lại. "
        "Chọn cấu hình trên các phân hoạch con của 4 fold fit. GBDT chọn số vòng bằng các mốc "
        "16/32/64/96, dừng xét sau hai mốc liên tiếp không cải thiện. "
        f"Backend GBDT là {info['gbdt_backend']}. Bản khóa chọn siêu tham số theo trung bình "
        "các kết quả CV bên trong trước khi refit đủ 565 user Validation.",
        "",
        "Các rank feature được chuẩn hóa theo candidate của từng user. Các scalar được fit trung bình "
        "và độ lệch chuẩn từ các user train của từng lượt fit. Giá trị ranking thiếu được điền 0 sau "
        "chuẩn hóa và scalar thiếu được điền bằng trung bình train. "
        "Tổ hợp content dùng SVD 32 chiều và trừ 0,15 lần cosine từ game bị chê. "
        "Đối chứng late fusion giữ alpha 0,3 từ Pha 2.",
        "",
        f"## Paired bootstrap cho {best}",
        "",
        "Khoảng tin cậy percentile 95% với 2.000 lần lấy mẫu lại theo user. "
        "CI mô tả các dự đoán out-of-fold đã chọn trên Validation.",
        "",
        "| Đối chứng | Δ NDCG@20 và CI 95% |",
        "|---|---:|",
    ])
    for name, summary in metrics["paired_best_reranker"].items():
        lines.append(f"| {name} | {interval(summary)} |")
    lines += [
        "",
        "## Content-LightGCN",
        "",
        "Chiếu vector SVD đã chuẩn hóa vào item embedding tầng 0. Scale, dropout và L2 của riêng "
        "phép chiếu được chọn từ bốn fold còn lại. Bảng dưới đối chiếu trên ba seed khớp nhau.",
        "",
        "| Đối chứng | Δ NDCG@20 và CI 95% |",
        "|---|---:|",
    ]
    for name, summary in metrics["content_lightgcn_paired"].items():
        lines.append(f"| {name} | {interval(summary)} |")

    cf = metrics["best_cf_reranker"]
    lines += [
        "",
        "## Nhóm độ phổ biến của game target",
        "",
        "| Số cạnh dương | User | LightGCN gốc | BPR+neg | RP3β | CF-only | Reranker tốt nhất "
        "| Δ so với RP3β và CI 95% | Δ so với BPR+neg và CI 95% |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for group, data in metrics["subgroups"].items():
        label = group.replace("<=", "≤")
        cells = [
            f"{data['metrics_by_model'][name][OBJECTIVE]:.5f}"
            for name in ("LightGCN original", "LightGCN BPR+neg", "RP3Beta", cf, best)
        ]
        ci = data["best_reranker_paired"]
        lines.append(
            f"| {label} | {data['users']} | " + " | ".join(cells)
            + f" | {interval(ci['RP3Beta'])} | {interval(ci['LightGCN BPR+neg'])} |"
        )

    selected = metrics["rerankers"][best]
    family = best.split("/")[0]
    kind = "Hệ số có dấu"
    if family == "gbdt":
        kind = "Tỷ trọng gain" if info["gbdt_backend"] == "lightgbm" else "Giảm NDCG@20 khi hoán vị"
    features = {name for fold in selected["folds"] for name in fold["importance"]}
    means = {
        name: fmean(fold["importance"].get(name, 0.0) for fold in selected["folds"]) for name in features
    }
    lines += [
        "",
        f"## {kind} của {best}",
        "",
        "Trung bình trên năm mô hình ngoài fold. Feature tùy chọn được tính 0 ở fold không sử dụng.",
        "",
        f"| Feature | {kind} |",
        "|---|---:|",
    ]
    for name, value in sorted(means.items(), key=lambda item: (-abs(item[1]), item[0])):
        display = name.replace("*", " × ")
        lines.append(f"| {display} | {value:+.6f} |")
    frequencies = Counter(fold["settings"]["normalization"] for fold in selected["folds"])
    lines += [
        "",
        f"## Cấu hình khóa · {winner}",
        "",
        f"Chọn theo NDCG@20 Validation **{winner_score:.5f}**. Reranker tốt nhất chọn "
        + ", ".join(f"{method} ở {count} fold" for method, count in sorted(frequencies.items())) + ".",
        "",
        "Khi được duyệt, script sẽ fit cấu hình reranker đã khóa từ bảng Validation có nhãn, "
        "sau đó mở Test và dựng lại feature theo refit trước 2025-01-01 UTC. "
        "Snapshot, manifest, seen mask, candidate sets và tie-break theo chuỗi item_id "
        "được kiểm tra bằng evaluator dùng chung.",
        "",
        f"- Source benchmark `{info['source_commit']}`.",
        f"- SHA-256 evaluation manifest `{info['evaluation_manifest_sha256']}`.",
        "- [Cấu hình khóa và thứ tự feature](locked_config.json).",
        "- [Metrics, grid, lựa chọn theo fold và subgroup](metrics.json).",
        "- [Ranks và fold theo user](per_user_ranks.json).",
        "",
    ]
    return "\n".join(lines)
