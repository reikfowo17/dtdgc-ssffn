# Tiến độ nghiên cứu: phát hiện cơn trên bệnh nhân mới

**19/12/2026** · [Mục lục](README.md) · [Nhật ký các phiên trước](99-luu-tru/nhat-ky-nghien-cuu-den-18-12-2026.md)

V1 cải thiện khả năng phân biệt cửa sổ so với DTDGC ở seed 7. **Chưa có bằng chứng về ưu thế ổn định ở mức cơn.** Kết quả V1 trong bảng dùng phép chiếu gốc. Bản V1 + `channel_conv` mới có [hai ca local](../results/05_ablation_chb_s7/v1_channel_conv_local/results/) là `chb11` và `chb21`.

## Phạm vi bài hội nghị

Trọng tâm là CP: phát hiện cơn trên người chưa tham gia huấn luyện mô hình của fold đích. Dùng tên *Limited-source cross-patient seizure detection under a shared chronological evaluation protocol*. PS kiểm tra học riêng từng bệnh nhân. FT60, FT180 và FT300 đo tác dụng của tinh chỉnh. Đánh giá cả phát hiện cơn liên tục và độ bền khi có nhiễu.

Baseline DTDGC seed 7 có 24 ca CHB-MIT (23 người, 174 cơn test, khoảng 689,2 giờ nền) và 79 ca Helsinki (446 cơn test theo nhãn đa số, khoảng 89,1 giờ nền). Hai bộ dùng mô hình huấn luyện riêng. [Quy trình chia tập](02-benchmark/chia-du-lieu-va-kiem-tra-output.md) quy định ca nào đủ điều kiện PS và FT.

## CHB-MIT: so sánh CP, seed 7

Các chỉ số cửa sổ tính trung bình theo 24 ca. Hai cột cuối ghi **độ nhạy theo cơn gộp (%) / FA/h thực tế** tại từng ngân sách lựa chọn. FA/h là số báo giả trên một giờ nền.

| Mô hình | AUROC (%) | Balanced accuracy (%) | F1 cửa sổ (%) | Mục tiêu 1 FA/h | Mục tiêu 2 FA/h |
|---|---:|---:|---:|---:|---:|
| DTDGC tái lập | 78,91 | 69,24 | 4,08 | 19,0 / 1,20 | 31,6 / 2,02 |
| Mean5 | 80,35 | 71,85 | 10,54 | 23,0 / 1,24 | 33,9 / 3,62 |
| V1 Full | 81,86 | 74,39 | 11,75 | 25,9 / 1,15 | 31,0 / 2,18 |
| EEGNet | 84,33 | 73,20 | 11,78 | 24,1 / 1,28 | 32,2 / 2,11 |

Nguồn: [kết quả từng ca](../results/05_ablation_chb_s7/) và [so sánh trên cùng 23 người](../results/05_ablation_chb_s7/comparison.md). Mục tiêu 1 FA/h: V1 hơn DTDGC 6,9 điểm phần trăm, CI 95% từ −0,6 đến +17,5, p = 0,155. Mục tiêu 2 FA/h: −0,6 điểm, p = 0,428. Mean5 đạt 33,9% với 3,62 FA/h, vượt xa ngân sách 2. Không xếp hạng theo độ nhạy khi mức báo giả thực tế chênh nhiều.

[Ba seed 7, 11, 23](../results/06_seeds_eegnet_vs_dtdgc/report_3seeds.md) chỉ so sánh DTDGC với EEGNet. CP ở mục tiêu 1 FA/h: 21,5% / 1,21 so với 24,5% / 1,29 (p = 0,071). Ở mục tiêu 2: 33,5% / 2,06 so với 30,8% / 2,17 (p = 0,463). Ưu thế EEGNet ở PS không đủ để suy ra ưu thế ở CP.

## Thay đổi kiến trúc cần kiểm chứng

- [V1](../src/models.py): ba kernel 5, 19, 51 mẫu bên trong mỗi giây. Sau hợp nhất, lấy trung bình và cực đại rồi xử lý ngữ cảnh 1, 3, 5 giây bằng tích chập đệm trái. Tính nhân quả này áp dụng cho đầu xử lý ngữ cảnh. Chưa xác nhận độ trễ toàn hệ thống.
- [Channel Conv](../src/spectral_graph.py): thay trung bình qua điện cực và `Linear(320,3584)` bằng `Conv1d(90,56,1)`. Phép chiếu học trọng số riêng cho từng cặp dải tần và kênh, trộn 90 đầu vào thành 56 đặc trưng. Hai ma trận kề ngang và dọc vẫn cố định.
- Số tham số đã đếm với `width=64`, `features=56`, `cwt=scales150`: DTDGC 1.414.821, Channel Conv 269.453, V1 1.518.113, V1 + Channel Conv 372.745. Bản kết hợp giảm 73,65% so với DTDGC. Cần đo riêng thời gian suy luận và bộ nhớ.

## Việc tiếp theo khi có kết quả notebook

1. [Kiểm tra output](02-benchmark/chia-du-lieu-va-kiem-tra-output.md) V1 + Channel Conv, Channel Conv, DeepConvNet và TCN. Thư mục local không xác nhận tiến độ trên Colab. Chờ người chạy gửi kết quả, tránh gửi trùng job.
2. So sánh trên cùng người, cùng seed, nhãn và khoảng test. Báo thêm AUPRC, Event-F1, độ trễ, số người có cơn nhưng không phát hiện được cơn nào và khoảng tin cậy theo người.
3. [Ghi rõ giới hạn hiệu chỉnh](fa-calibration-plan.md). Ưu tiên tách validation theo người trong mỗi fold trước khi khẳng định mô hình giữ đúng ngân sách trên bệnh nhân mới.
4. Dùng [đối chiếu nghiên cứu](01-nghien-cuu/doi-chieu-10-nghien-cuu-eeg.md) để chọn đối chứng. Giữ đồ thị thích nghi và cơ chế hợp nhất theo độ nhiễu cho giai đoạn sau.
