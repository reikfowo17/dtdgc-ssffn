# Tiến độ nghiên cứu: phát hiện cơn trên bệnh nhân mới

**20/12/2026** · [Mục lục](README.md) · [Nhật ký các phiên trước](99-luu-tru/nhat-ky-nghien-cuu-den-18-12-2026.md)

**V1 + Channel Conv tăng AUROC cửa sổ CP so với Original ở 19/23 người** sau khi lấy trung bình ba seed. Chưa có bằng chứng vượt EEGNet ở CP hoặc cải thiện ổn định ở mức cơn. [Đối chiếu phương pháp CP](01-nghien-cuu/danh-gia-cp-va-hoc-kenh-eeg.md) giải thích vì sao ưu tiên so kiến trúc trên cùng benchmark liên tục.

## Phạm vi bài hội nghị

Ngày 20/12, [bảng tổng hợp](../results/04_chb_benchmark/reports/summary_all_runs.md) ghi 19/30 lượt hoàn chỉnh (đã gộp 5 lượt đủ 24 ca từ `tmp/` và hiệu chỉnh FA/h). [Thử nghiệm CP First/Multi](02-benchmark/cp-first-vs-multi.md) là đối chứng phụ về dữ liệu nguồn. Các bảng PS, CP và FT chính vẫn theo mốc kết thúc cơn đầu.

Trọng tâm là CP: phát hiện cơn trên người chưa tham gia huấn luyện mô hình của fold đích. Dùng tên *Limited-source cross-patient seizure detection under a shared chronological evaluation protocol*. PS kiểm tra học riêng từng bệnh nhân. FT60, FT180 và FT300 đo tác dụng của tinh chỉnh. Đánh giá cả phát hiện cơn liên tục và độ bền khi có nhiễu.

Baseline DTDGC seed 7 có 24 ca CHB-MIT (23 người, 174 cơn test, khoảng 689,2 giờ nền) và 79 ca Helsinki (446 cơn test theo nhãn đa số, khoảng 89,1 giờ nền). Hai bộ dùng mô hình huấn luyện riêng. [Quy trình chia tập](02-benchmark/chia-du-lieu-va-kiem-tra-output.md) quy định ca nào đủ điều kiện PS và FT.

## CHB-MIT: V1 + Channel Conv trên ba seed

AUROC cửa sổ (%), trung bình theo 24 mã ca. Số liệu V1 + CC lấy từ 72 JSON Kaggle trong `D:\NCKH\tmp\check19_v1cc711\results` và `D:\NCKH\tmp\check19_v1cc23mean\results`, thư mục `v1_channel_conv_s{seed}`. Đã đối chiếu mã ca, người, seed, chế độ smoke, danh sách nguồn, giới hạn mẫu và `test_files` với Original cùng seed. Chưa có đủ NPZ của V1 + CC trong bảng tổng hợp để kiểm tra từng giây và hiệu chỉnh báo động.

| Mô hình | Seed | PS | CP |
|---|---|---:|---:|
| V1 + CC | 7 | 94,14 | 84,02 |
| V1 + CC | 11 | 92,76 | 84,13 |
| V1 + CC | 23 | 92,28 | 83,21 |
| V1 + CC | Trung bình ba seed | 93,06 | 83,79 |
| Original | Trung bình ba seed | 88,12 | 79,33 |
| EEGNet | Trung bình ba seed | 91,45 | 84,22 |

Theo 24 mã ca, V1 + CC tăng 4,46 điểm phần trăm CP so với Original. [Kiểm định ghép cặp](../scripts/summarize_runs.py#L59) dùng 23 người, gộp 01/21 và lấy trung bình qua seed. Vì trọng số của người có hai mã ca thay đổi, trung bình chênh lệch theo người khác hiệu hai số trong bảng. CI 95% dùng bootstrap 10.000 lần theo người, p Wilcoxon chưa hiệu chỉnh so sánh nhiều lần.

| V1 + CC trừ đối chứng | Chế độ | Δ AUROC theo người, điểm phần trăm (CI 95%) | Người tăng/giảm | p |
|---|---|---:|---:|---:|
| Original | CP | +4,3 (+2,7 đến +6,0) | 19/4 | <0,001 |
| EEGNet | CP | −0,3 (−2,9 đến +2,4) | 8/15 | 0,560 |
| Original | PS | +4,8 (+3,1 đến +6,8) | 22/1 | <0,001 |
| EEGNet | PS | +1,7 (+0,5 đến +2,8) | 18/5 | 0,007 |

V1 + CC tăng cả PS lẫn CP so với Original. Khoảng cách PS trừ CP theo mã ca vẫn là 9,27 điểm so với 8,79 điểm ở Original. Chưa có bằng chứng kiến trúc mới thu hẹp khoảng cách này. Khoảng tin cậy của so sánh CP với EEGNet chứa cả mức tăng và giảm, chưa chứng minh hai mô hình tương đương.

## CHB-MIT: so sánh CP, seed 7

Các chỉ số cửa sổ tính trung bình theo 24 ca. Hai cột cuối ghi **độ nhạy theo cơn gộp (%) / FA/h thực tế** tại từng ngân sách lựa chọn. FA/h là số báo giả trên một giờ nền.

| Mô hình | AUROC (%) | Balanced accuracy (%) | F1 cửa sổ (%) | Mục tiêu 1 FA/h | Mục tiêu 2 FA/h |
|---|---:|---:|---:|---:|---:|
| DTDGC tái lập | 78,91 | 69,24 | 4,08 | 19,0 / 1,20 | 31,6 / 2,02 |
| Mean5 | 80,35 | 71,85 | 10,54 | 23,0 / 1,24 | 33,9 / 3,62 |
| V1 Full | 81,86 | 74,39 | 11,75 | 25,9 / 1,15 | 31,0 / 2,18 |
| EEGNet | 84,33 | 73,20 | 11,78 | 24,1 / 1,28 | 32,2 / 2,11 |

Nguồn: [kết quả từng ca](../results/04_chb_benchmark/) và [so sánh trên cùng 23 người](../results/04_chb_benchmark/reports/ablation_s7.md). Mục tiêu 1 FA/h: V1 hơn DTDGC 6,9 điểm phần trăm, CI 95% từ −0,6 đến +17,5, p = 0,155. Mục tiêu 2 FA/h: −0,6 điểm, p = 0,428. Mean5 đạt 33,9% với 3,62 FA/h, vượt xa ngân sách 2. Không xếp hạng theo độ nhạy khi mức báo giả thực tế chênh nhiều.

[Ba seed 7, 11, 23](../results/04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md) chỉ so sánh DTDGC với EEGNet. CP ở mục tiêu 1 FA/h: 21,5% / 1,21 so với 24,5% / 1,29 (p = 0,071). Ở mục tiêu 2: 33,5% / 2,06 so với 30,8% / 2,17 (p = 0,463). Ưu thế EEGNet ở PS không đủ để suy ra ưu thế ở CP.

## Thay đổi kiến trúc cần kiểm chứng

- [V1](../src/models.py): ba kernel 5, 19, 51 mẫu bên trong mỗi giây. Sau hợp nhất, lấy trung bình và cực đại rồi xử lý ngữ cảnh 1, 3, 5 giây bằng tích chập đệm trái. Tính nhân quả này áp dụng cho đầu xử lý ngữ cảnh. Chưa xác nhận độ trễ toàn hệ thống.
- [Channel Conv](../src/spectral_graph.py): thay trung bình qua điện cực và `Linear(320,3584)` bằng `Conv1d(90,56,1)`. Phép chiếu học trọng số riêng cho từng cặp dải tần và kênh, trộn 90 đầu vào thành 56 đặc trưng. Hai ma trận kề ngang và dọc vẫn cố định.
- Số tham số đã đếm với `width=64`, `features=56`, `cwt=scales150`: DTDGC 1.414.821, Channel Conv 269.453, V1 1.518.113, V1 + Channel Conv 372.745. Bản kết hợp giảm 73,65% so với DTDGC. Cần đo riêng thời gian suy luận và bộ nhớ.

## Việc tiếp theo khi có kết quả notebook

1. [Kiểm tra output](02-benchmark/chia-du-lieu-va-kiem-tra-output.md) khi có đủ NPZ V1 + Channel Conv, Channel Conv, DeepConvNet và TCN. Đối chiếu cả hai tài khoản Kaggle trước khi dùng GPU để tránh gửi trùng job.
2. So sánh trên cùng người, cùng seed, nhãn và khoảng test. Báo thêm AUPRC, Event-F1, độ trễ, số người có cơn nhưng không phát hiện được cơn nào và khoảng tin cậy theo người.
3. [Ghi rõ giới hạn hiệu chỉnh](fa-calibration-plan.md). Ưu tiên tách validation theo người trong mỗi fold trước khi khẳng định mô hình giữ đúng ngân sách trên bệnh nhân mới.
4. Dùng [đối chiếu nghiên cứu](01-nghien-cuu/doi-chieu-10-nghien-cuu-eeg.md) để chọn đối chứng. Giữ đồ thị thích nghi và cơ chế hợp nhất theo độ nhiễu cho giai đoạn sau.
