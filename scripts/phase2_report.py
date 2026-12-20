"""Render the standalone Phase 2 validation report."""

OBJECTIVE = "ndcg_at_20"


def delta_summary(result):
    entry = result["metrics"][OBJECTIVE]
    lo, hi = entry["ci95_percentile"]
    return f"{entry['mean_delta']:+.5f} [{lo:+.5f}, {hi:+.5f}]"


def render(metrics):
    provenance = metrics["provenance"]
    supplement = metrics["supplement"]
    gamma = supplement["gamma_0.5"]["metrics"][OBJECTIVE]
    mapping = metrics["mapping"]
    stats = mapping["validation"]
    development = mapping["development"]
    selected = development["selected"]
    backend = mapping["backend"]["name"]
    lines = [
        "# Pha 2 · Opinion Mining và biểu diễn review",
        "",
        f"Kết quả Validation Snapshot 2 trên Kaggle CPU, {provenance['users']} user và "
        f"{provenance['candidate_pairs']:,} cặp candidate. Cutoff text là 2024-01-01 00:00 UTC. "
        f"Thời gian chạy Pha 2: {provenance['seconds']:.1f}s. Test tiếp tục khóa đến hết Pha 3.",
        "",
        "## Bổ sung Pha 1",
        "",
        f"BPR + negative reviews, 10 epoch, γ = 0,5 đạt NDCG@20 **{gamma:.5f}** "
        f"so với {supplement['gamma_0_ndcg_at_20']:.5f} ở γ = 0. "
        f"Chênh lệch và CI 95% là {delta_summary(supplement['paired_vs_gamma_0'])}. "
        f"Cấu hình BPR dẫn đầu theo trung bình ba seed là **{supplement['winner']}**.",
        "",
        "## Semantic mapping DeBERTa",
        "",
        (
            f"Backend thử nghiệm {backend}. Giữ exact cue vì các ngưỡng cosine thử nghiệm không cải thiện "
            "F1 đồng thuận review/aspect trên 50 review phát triển."
            if mapping["selected_threshold"] > 1 else
            f"Backend {backend}. Ngưỡng {mapping['selected_threshold']:.2f} được chọn theo F1 đồng thuận "
            "review/aspect trên 50 review phát triển."
        )
        + " Term khớp nhiều aspect bị bỏ qua. Nhãn tham chiếu là bản nháp AI chưa được người gán nhãn xác nhận.",
        "",
        "| Ánh xạ | Term cứu thêm | Độ phủ term | F1 đồng thuận phát triển | Đồng thuận sentiment |",
        "|---|---:|---:|---:|---:|",
    ]
    selected_label = "Cấu hình đã chọn (exact cue)" if mapping["selected_threshold"] > 1 else "Sau semantic mapping"
    for label, row in (("Exact cue", development["exact"]), (selected_label, selected)):
        agreement = row["AI_draft_agreement"]
        sentiment = agreement["sentiment_on_matched"]
        lines.append(
            f"| {label} | {row['mapping']['rescued']} | {row['mapping']['mapping_coverage']:.1%} | "
            f"{agreement['micro']['f1']:.4f} | {sentiment['correct']}/{sentiment['matched_pairs']} |"
        )

    lines.extend([
        "",
        f"Trong nguồn raw đủ điều kiện trên Validation, cứu **{stats['rescued']:,}** trên "
        f"{stats['rescued'] + stats['unmatched']:,} term unmatched. Độ phủ mapping tăng "
        f"từ {stats['exact_coverage']:.2%} lên **{stats['mapping_coverage']:.2%}** "
        f"trên {stats['raw']:,} term từ {stats['reviews_with_raw_terms']:,} review.",
        "",
        "| Aspect | Term đã ánh xạ | Term cứu thêm |",
        "|---|---:|---:|",
    ])
    for aspect, count in stats["terms_by_aspect"].items():
        lines.append(f"| {aspect} | {count} | {stats['rescued_by_aspect'][aspect]} |")

    lines.extend([
        "",
        "## Độ phủ và tương quan với item-only",
        "",
        f"Lịch sử có {stats['eligible_text_reviews']:,} review text hợp lệ trên "
        f"{stats['eligible_text_items']} game. Bộ lọc dùng timestamp khả dụng nghiêm ngặt "
        f"và danh sách loại trừ gồm {stats['exclusion_ids']:,} review target của hai cửa sổ. "
        "Nguồn lexicon được trích lại trên toàn bộ text hợp lệ, kể cả review ngắn. "
        "DeBERTa dùng term có sẵn trong lịch sử hợp lệ.",
        "",
        "Một user được tính có điểm khi ít nhất một cặp candidate có điểm. "
        "Spearman dùng các cặp hữu hiệu của từng user và bỏ dãy hằng. "
        "Mốc chẩn đoán cũ là 0,8174. Số user có tương quan xuất hiện trong cột cuối "
        "vì giao của các cặp hữu hiệu có thể thay đổi theo tín hiệu.",
        "",
        "| Biểu diễn | Tín hiệu | User có điểm | Cặp có điểm | Spearman trung vị (user) |",
        "|---|---|---:|---:|---:|",
    ])
    for name, fields in metrics["diagnostics"].items():
        for field, result in fields.items():
            if not isinstance(result, dict):
                continue
            c = result["coverage"]
            s = result["spearman_vs_item_only"]
            value = f"{s['median']:.4f}" if s["median"] is not None else "–"
            lines.append(
                f"| {name} | {field} | {c['users']}/{c['total_users']} ({c['users']/c['total_users']:.2%}) | "
                f"{c['pairs']}/{c['total_pairs']} ({c['pairs']/c['total_pairs']:.2%}) | {value} ({s['users']}) |"
            )
    lines.extend([
        "",
        "Profile net dùng chênh lệch tỷ lệ khen và chê qua 10 aspect, shrinkage k = 2. "
        "Bản 20 chiều giữ riêng hai tỷ lệ. Hồ sơ lịch sử dùng centroid có decay γ = 0,5 "
        "và trừ 0,15 centroid game bị chê. Điểm residual lấy cosine quy về [0, 1] trừ "
        "điểm chất lượng cộng đồng (trung bình net qua 10 aspect, quy về [0, 1]). "
        "Content dùng word TF-IDF 1–2 gram và SVD. Cosine âm bằng 0 nếu user chưa review tiêu cực.",
        "",
        "## Fusion theo 5 fold user",
        "",
        "Mỗi fold chọn alpha theo NDCG@20 trên bốn fold còn lại. Content chọn đồng thời "
        "số chiều với alpha. Điểm cosine với game bị chê đổi dấu khi ghép. "
        "Alpha bằng 0 giữ nguyên thứ hạng backbone. Các CI ghép cặp "
        "resample 2.000 lần theo user trên dự đoán ngoài fold và lấy trung bình trên seed "
        "cho LightGCN (2026, 2027, 2028). CI subgroup bỏ qua bước chọn lại alpha.",
        "",
    ])
    for backbone, signals in metrics["fusion"].items():
        baseline = next(iter(signals.values()))["baseline_metrics"]
        lines.extend([
            f"### {backbone}",
            "",
            f"Backbone Validation NDCG@20 **{baseline[OBJECTIVE]:.5f}**. ",
            "",
            "| Tín hiệu | NDCG@20 | Δ và CI 95% | Alpha theo fold |",
            "|---|---:|---:|---|",
        ])
        for name, result in signals.items():
            alpha = ", ".join(f"{fold['alpha']:g}" for fold in result["folds"])
            dims = (
                " (" + ", ".join(fold["signal"].removeprefix("content_") for fold in result["folds"]) + ")"
                if name.startswith("review_content") else ""
            )
            lines.append(f"| {name} | {result['metrics'][OBJECTIVE]:.5f} | "
                         f"{delta_summary(result['paired'])} | {alpha}{dims} |")
        lines.extend([
            "",
            "Chênh lệch NDCG@20 theo bậc dương của game target và CI 95%. "
            + ", ".join(f"{group} có {users} user" for group, users in metrics["subgroup_users"].items()) + ".",
            "",
            "| Tín hiệu | ≤50 | 51–100 | >100 |",
            "|---|---:|---:|---:|",
        ])
        for name, result in signals.items():
            columns = " | ".join(
                delta_summary(result["subgroups"][group]["paired"])
                if result["subgroups"][group]["users"] else "–" for group in ("<=50", "51-100", ">100")
            )
            lines.append(f"| {name} | {columns} |")
        lines.append("")
    lines.extend([
        "## Tái lập",
        "",
        f"- Source commit `{provenance['source_commit']}`.",
        f"- Evaluation manifest SHA-256 `{provenance['evaluation_manifest_sha256']}`.",
        f"- Split manifest SHA-256 `{provenance['split_manifest_sha256']}`.",
        "- [Metrics, SHA-256 đầu vào và kết quả theo fold](metrics.json).",
        "- [Cấu hình](config.json), [ranks theo user](per_user_ranks.json) và "
        "[kiểm tra bổ sung LightGCN](lightgcn_supplement.json).",
        "",
    ])
    return "\n".join(lines)
