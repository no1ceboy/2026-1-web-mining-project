"""Render the locked Snapshot 2 Test benchmark."""

METRICS = ("recall_at_10", "ndcg_at_10", "recall_at_20", "ndcg_at_20")


def format_scores(values, fields):
    return " | ".join(f"{values[key]:.5f}" if key in values else "–" for key in fields)


def interval(row):
    low, high = row["ci95_percentile"]
    return f"{row['mean_delta']:+.5f} [{low:+.5f}, {high:+.5f}]"


def render(data, order, subgroup_models):
    p = data["provenance"]
    checks = data["baseline_parity"]
    parity = all(all(value for key, value in row.items() if key.endswith("_parity")) for row in checks.values())
    run = data["locked_model_settings"]
    lines = [
        "# Snapshot 2 · Benchmark Test chốt cuối",
        "",
        f"Một lượt chấm trên {p['users']} user Test và {p['candidates']:,} cặp candidate. "
        f"Cột Validation lấy từ các artifact đã duyệt trên {p['validation_users']} user.",
        "",
        "| Mô hình | Val R@10 | Val NDCG@10 | Val R@20 | Val NDCG@20 "
        "| Test R@10 | Test NDCG@10 | Test R@20 | Test NDCG@20 |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for name in order:
        lines.append(f"| {name} | {format_scores(data['validation'][name], METRICS)} | "
                     f"{format_scores(data['test'][name], METRICS)} |")
    lines += [
        "",
        "Các dòng Lexicon v0 và DeBERTa v0 tái lập benchmark thăm dò từ các score đã lưu trên main. "
        "Những score này dùng giao thức text lịch sử của v0. Các feature văn bản Pha 2–3 "
        "yêu cầu trường khả dụng text tường minh và có cutoff riêng.",
        "",
        "RP3β late fusion dùng SVD 16 chiều và α = 0,1 trên Test, theo lựa chọn xuất hiện ở ba trong năm fold "
        "Validation (hai fold dùng α = 0,2). Cột Validation của dòng này là kết quả out-of-fold đã lưu. "
        "LightGCN late fusion dùng 32 chiều và α = 0,3, nhất quán ở cả năm fold.",
        "",
        "## Paired bootstrap trên Test",
        "",
        "Khoảng tin cậy 95% percentile từ 2.000 lần lấy mẫu lại theo user, ghép seed khi có seed.",
        "",
        "| Mô hình | Đối chứng | Δ Recall@10 và CI | Δ NDCG@10 và CI | Δ Recall@20 và CI | Δ NDCG@20 và CI |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for item in data["test_paired_bootstrap"]:
        values = item["comparison"]["metrics"]
        lines.append(f"| {item['model']} | {item['reference']} | "
                     + " | ".join(interval(values[key]) for key in METRICS) + " |")
    lines += [
        "",
        "## Test theo số cạnh dương của game target trong đồ thị refit",
        "",
        "| Mô hình | ≤50 R@20 | ≤50 NDCG@20 | 51–100 R@20 | 51–100 NDCG@20 | >100 R@20 | >100 NDCG@20 |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    groups = data["test_subgroups"]
    for name in subgroup_models:
        cells = [format_scores(groups[g]["metrics"][name], ("recall_at_20", "ndcg_at_20"))
                 for g in ("<=50", "51-100", ">100")]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += [
        "",
        "Số user từng nhóm  "
        + ", ".join(f"{group} có {row['users']} user" for group, row in groups.items()) + ".",
        "",
        "## Hệ số thực tế của Full Linear + Interaction",
        "",
        "Hệ số lấy từ mô hình fit một lần trên đủ 565 user Validation. "
        "Các tích tương tác dùng giá trị đã chuẩn hóa của từng thành phần.",
        "",
        "| Feature | Hệ số |",
        "|---|---:|",
    ]
    for name, value in sorted(data["winner_standardized_weights"].items(), key=lambda row: (-abs(row[1]), row[0])):
        display = name.replace("*", " × ")
        lines.append(f"| {display} | {value:+.7f} |")
    lines += [
        "",
        "## Độ phủ và Spearman trên Test",
        "",
        "Một user có độ phủ nếu ít nhất một cặp có điểm. Spearman tính trong từng user trên các cặp có điểm, "
        "bỏ dãy hằng, rồi lấy trung vị. Item-only dùng điểm chất lượng cộng đồng từ hồ sơ Lexicon v0 refit. "
        "Content negative bằng 0 khi user chưa có phản hồi tiêu cực.",
        "",
        "| Feature | User có điểm | Cặp có điểm | Spearman trung vị (số user dùng được) |",
        "|---|---:|---:|---:|",
    ]
    for feature, stats in data["test_feature_diagnostics"].items():
        correlation = stats["spearman_vs_item_only"]
        value = "–" if correlation["median"] is None else f"{correlation['median']:.5f}"
        lines.append(
            f"| {feature} | {stats['users']}/{stats['total_users']} ({stats['users']/stats['total_users']:.2%}) | "
            f"{stats['pairs']}/{stats['total_pairs']} ({stats['pairs']/stats['total_pairs']:.2%}) "
            f"| {value} ({correlation['users']}) |"
        )
    a = data["refit_audit"]
    lines += [
        "",
        "## Đối chiếu benchmark gốc và nguồn dữ liệu",
        "",
        f"Kết quả đối chiếu metrics, seed và hạng của từng user với JSON trên main **{'khớp toàn bộ' if parity else 'có sai lệch'}**.",
        "",
        "| Đối chứng | Metrics | Từng seed | Hạng từng user |",
        "|---|---|---|---|",
    ]
    for name, row in checks.items():
        states = ["Khớp" if row[key] else "Khác" for key in (
            "metric_parity", "seed_metric_parity", "per_user_rank_parity",
        )]
        lines.append(f"| {name} | " + " | ".join(states) + " |")
    lines += [
        "",
        f"Đồ thị refit có {a['interaction_rows']:,} phản hồi với thời điểm tương tác và khả dụng trước cutoff, "
        f"bao gồm {a['past_validation_reviews_kept_as_interactions']} phản hồi Validation đã trở thành lịch sử "
        "theo giao thức Snapshot 2. Số review target của Test trong lịch sử đồ thị là 0. "
        f"Pipeline loại cả {a['all_target_review_ids_blocked_from_text']:,} ID target của hai cửa sổ "
        f"khỏi hồ sơ văn bản và dùng {a['strict_review_text_count']:,} review có mốc khả dụng text tường minh.",
        "",
        "Cả ba reranker và global scaler được fit từ artifact Validation trước khi mở đối tượng Test. "
        "CF-only LightGBM dùng cấu hình Validation đã lưu với percentile theo user, depth 3, 96 vòng và tắt PPR. "
        "CF-only Linear + Interaction dùng z-score, L2 0,3 và tắt PPR. "
        "Full dùng khóa đã duyệt.",
        "",
        "## Provenance",
        "",
        f"- Commit chạy benchmark **{p['source_commit']}**. Commit Validation **{p['validation_source_commit']}**.",
        f"- Commit benchmark gốc trên origin/main **{p['legacy_main_commit']}**.",
        f"- SHA-256 khóa **{p['approved_lock_sha256']}**.",
        f"- SHA-256 snapshot manifest **{p['snapshot_manifest_sha256']}**.",
        f"- SHA-256 split manifest **{p['split_manifest_sha256']}**.",
        f"- SHA-256 evaluation manifest **{p['evaluation_manifest_sha256']}**.",
        f"- Seeds {p['seeds']}. Cutoff Validation {p['validation_cutoff_utc']}. Cutoff refit Test {p['test_cutoff_utc']}.",
        f"- Python {p['python']}. {p['platform']}. "
        + ", ".join(f"{name} {version}" for name, version in p["libraries"].items() if version) + ".",
        f"- CPU {p['hardware']['cpu']}, {p['hardware']['logical_cpus']} logical CPU, "
        f"{p['hardware']['torch_threads']} thread PyTorch.",
        f"- Runtime {p['runtime_seconds']['total']:.2f} giây, trong đó fit reranker Validation "
        f"{p['runtime_seconds']['validation_fit']:.2f} giây.",
        "- [Metrics, chi tiết hash và scaler](final_metrics.json).",
        "- [Hạng theo user, nhóm phổ biến và seed](final_per_user_ranks.json).",
        "- [Cấu hình đã duyệt](locked_config.json).",
        "",
    ]
    return "\n".join(lines)
