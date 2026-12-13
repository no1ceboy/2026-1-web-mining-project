# Nhật ký gán nhãn của Member 3

Bản nháp AI đã bao phủ **50 review phát triển**, 10 review mỗi game, với **131 dòng nhãn**. Cả 131 đoạn bằng chứng khớp nguyên văn với review gốc. Nhãn mang mã ai_codex_dev_draft và đang chờ người rà soát.

[Bộ 50 review phát triển](https://github.com/no1ceboy/2026-1-web-mining-project/blob/fe779308a993306280b5c80ce85482b087315ef6/outputs/annotation_batch_v0.csv) · [CSV và báo cáo kiểm tra trên Kaggle](https://www.kaggle.com/code/minhhuyen3012nguyen/web-mining-steam-50-review-ai-draft-fe77930/output)

Đã đối chiếu theo ID review với bộ đánh giá của Member 4. **0/200 mẫu đánh giá trùng với 50 mẫu dưới đây**. Các phần A1–A4 vẫn cần được gán nhãn người theo phân công của Member 4. Nhóm có thể dùng bảng dưới đây để tránh tạo thêm bản nháp AI cho cùng các review phát triển. Với phần gán nhãn chéo, người gán nhãn thứ hai đọc review gốc độc lập.

[Danh sách 200 review đánh giá](https://github.com/no1ceboy/2026-1-web-mining-project/blob/65800e94dd7d356de29895177491b58d78efdcc4/outputs/annotation_eval_v1/eval_ids_v1.txt) · [Phân công và quy tắc đánh giá](https://github.com/no1ceboy/2026-1-web-mining-project/blob/65800e94dd7d356de29895177491b58d78efdcc4/outputs/annotation_eval_v1/eval_batch_v1_manifest.json)

## Tổng số dòng theo khía cạnh

| Khía cạnh | Dòng nhãn |
| --- | ---: |
| audiovisual | 2 |
| cheating_moderation | 14 |
| developer_support | 7 |
| gameplay | 16 |
| matchmaking_ranking | 5 |
| modes_content | 11 |
| overall | 39 |
| performance_stability | 3 |
| players_community | 19 |
| story_characters | 7 |
| value_monetization | 8 |

## Danh sách 50 review phát triển

Cột nhãn liệt kê các cặp khía cạnh và cảm xúc. Một cặp có thể xuất hiện nhiều lần trong CSV nếu có nhiều đoạn bằng chứng.

| # | Review ID | Game | Khía cạnh và cảm xúc | Cần rà soát |
| ---: | --- | --- | --- | --- |
| 1 | 239288085 | Left 4 Dead 2 | cheating_moderation / negative, overall / negative | Có |
| 2 | 239385967 | Counter-Strike 2 | developer_support / negative, overall / negative |  |
| 3 | 240313861 | Portal 2 | overall / positive |  |
| 4 | 239587627 | Left 4 Dead 2 | developer_support / positive, modes_content / positive |  |
| 5 | 238988809 | Left 4 Dead 2 | overall / positive, players_community / positive |  |
| 6 | 240398043 | Team Fortress 2 | audiovisual / positive, cheating_moderation / negative, gameplay / positive, overall / positive, players_community / negative, story_characters / positive |  |
| 7 | 238423549 | Dota 2 | cheating_moderation / negative, gameplay / negative, matchmaking_ranking / negative, players_community / negative |  |
| 8 | 240044447 | Dota 2 | overall / positive, performance_stability / mixed |  |
| 9 | 240340949 | Portal 2 | gameplay / neutral |  |
| 10 | 239374443 | Counter-Strike 2 | cheating_moderation / negative, overall / negative |  |
| 11 | 240596337 | Portal 2 | overall / positive |  |
| 12 | 239883060 | Counter-Strike 2 | cheating_moderation / negative, overall / negative, overall / positive, players_community / negative, players_community / positive |  |
| 13 | 239467175 | Counter-Strike 2 | cheating_moderation / negative, overall / negative |  |
| 14 | 238229946 | Dota 2 | overall / positive |  |
| 15 | 239478092 | Counter-Strike 2 | gameplay / negative, gameplay / positive, modes_content / positive, overall / mixed, overall / positive, value_monetization / positive |  |
| 16 | 240343903 | Dota 2 | gameplay / negative, overall / negative | Có |
| 17 | 239610900 | Dota 2 | modes_content / neutral, overall / positive, value_monetization / neutral |  |
| 18 | 240328672 | Left 4 Dead 2 | modes_content / positive, overall / positive, players_community / positive |  |
| 19 | 239446775 | Dota 2 | cheating_moderation / negative, developer_support / negative, matchmaking_ranking / negative, value_monetization / negative |  |
| 20 | 238424243 | Dota 2 | developer_support / negative, players_community / negative |  |
| 21 | 239628772 | Counter-Strike 2 | players_community / negative |  |
| 22 | 239162121 | Portal 2 | gameplay / positive, modes_content / positive, overall / positive, story_characters / positive |  |
| 23 | 240422325 | Portal 2 | overall / positive, value_monetization / positive |  |
| 24 | 238306064 | Portal 2 | overall / positive |  |
| 25 | 238826503 | Left 4 Dead 2 | modes_content / positive, overall / positive, performance_stability / positive |  |
| 26 | 239662439 | Counter-Strike 2 | cheating_moderation / negative, developer_support / negative, gameplay / negative, matchmaking_ranking / negative, modes_content / negative, overall / negative, players_community / positive, value_monetization / negative |  |
| 27 | 239134939 | Team Fortress 2 | cheating_moderation / negative, overall / positive | Có |
| 28 | 240514361 | Left 4 Dead 2 | modes_content / positive, players_community / positive |  |
| 29 | 239125997 | Team Fortress 2 | cheating_moderation / positive, developer_support / negative, matchmaking_ranking / negative, modes_content / negative | Có |
| 30 | 240399894 | Dota 2 | overall / negative | Có |
| 31 | 239941567 | Left 4 Dead 2 | overall / positive |  |
| 32 | 239335500 | Counter-Strike 2 | cheating_moderation / negative, overall / negative |  |
| 33 | 239063630 | Counter-Strike 2 | overall / positive, value_monetization / neutral | Có |
| 34 | 238579355 | Team Fortress 2 | players_community / negative |  |
| 35 | 239178377 | Team Fortress 2 | cheating_moderation / negative, value_monetization / neutral |  |
| 36 | 239244807 | Team Fortress 2 | developer_support / negative, overall / negative, players_community / negative | Có |
| 37 | 240123573 | Portal 2 | gameplay / positive, modes_content / positive, overall / positive, value_monetization / positive |  |
| 38 | 238648395 | Counter-Strike 2 | cheating_moderation / negative, overall / negative |  |
| 39 | 239792396 | Left 4 Dead 2 | gameplay / positive, modes_content / positive, overall / positive |  |
| 40 | 238271193 | Team Fortress 2 | overall / positive |  |
| 41 | 240511464 | Left 4 Dead 2 | gameplay / positive, players_community / positive |  |
| 42 | 238241573 | Team Fortress 2 | overall / positive, players_community / positive |  |
| 43 | 238354247 | Portal 2 | gameplay / positive, story_characters / positive |  |
| 44 | 239260794 | Team Fortress 2 | matchmaking_ranking / negative |  |
| 45 | 240478172 | Dota 2 | gameplay / negative, overall / negative, players_community / negative, players_community / positive |  |
| 46 | 240556980 | Left 4 Dead 2 | gameplay / negative, gameplay / positive, overall / positive, performance_stability / negative, players_community / negative, players_community / positive |  |
| 47 | 239944755 | Portal 2 | overall / positive, story_characters / positive |  |
| 48 | 240290355 | Team Fortress 2 | overall / positive | Có |
| 49 | 240314843 | Portal 2 | audiovisual / positive, gameplay / positive, overall / positive, story_characters / positive |  |
| 50 | 238336562 | Dota 2 | cheating_moderation / negative, overall / negative, players_community / positive |  |

## Bản nháp AI cho worksheet A3

Bản nháp bao phủ 62 review A3 và mang mã annotator AI riêng. Nhóm có thể xem hồ sơ để biết review nào đã có gợi ý và giữ lượt gán nhãn người độc lập theo phân công của Member 4.

[CSV và nguồn gốc bản nháp A3](../../outputs/member3_a3_handoff_20261213/README.md)
