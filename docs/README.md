# DTDGC-SSFFN: tài liệu nghiên cứu

**Cập nhật nhanh cho cả nhóm: [tiến độ 22/12/2026](tien-do-2026-12-22.md).** Chi tiết: [tiến độ và kết quả CP](workspace-spec-memory.md). Nhóm đang đánh giá khả năng phát hiện cơn trên bệnh nhân mới khi dữ liệu huấn luyện của mỗi ca nguồn có giới hạn.

## 01 · Nghiên cứu và kiến trúc

- [Đối chiếu 10 nghiên cứu EEG](01-nghien-cuu/doi-chieu-10-nghien-cuu-eeg.md): kiến trúc, cách chia, đơn vị chấm và câu hỏi cho bài hội nghị.
- [Đối chiếu kiến trúc và hướng cải tiến, 22/12](01-nghien-cuu/doi-chieu-kien-truc-va-huong-cai-tien-2026-12-22.md): các bài 2024–2026, điểm trùng với ta và thứ tự việc nên thử.
- [Đánh giá CP và học kênh EEG](01-nghien-cuu/danh-gia-cp-va-hoc-kenh-eeg.md): SzCORE, chín nghiên cứu, giới hạn cơn nguồn và điều kiện cách ly người đích.
- [Phân tích từng khối DTDGC-SSFFN](phan-tich-kien-truc-dtdgc.md).
- [Các câu hỏi phản biện về protocol và V1](01-nghien-cuu/phan-bien-protocol-va-v1.md).

## 02 · Benchmark liên tục

- [Đối chứng First/Multi](02-benchmark/cp-first-vs-multi.md): giữ cùng số mẫu để đo tác dụng của nhiều cơn nguồn.
- [Chia tập và kiểm tra kết quả notebook](02-benchmark/chia-du-lieu-va-kiem-tra-output.md): CP, PS, FT, cache và điều kiện ghép ca.
- [Hiệu chỉnh ngưỡng và tính FA/h](fa-calibration-plan.md): cách đếm cảnh báo, giới hạn độc lập và thiết kế xác nhận.
- [Tra cứu kết quả](../results/README.md) · [Tổng hợp 19/30 lượt](../results/04_chb_benchmark/reports/summary_all_runs.md) · [Ablation seed 7](../results/04_chb_benchmark/reports/ablation_s7.md) · [EEGNet và DTDGC qua 3 seed](../results/04_chb_benchmark/reports/eegnet_vs_dtdgc_3seeds.md).

## 03 · Tái lập bài gốc

- [Kết quả 24 ca CHB-MIT](03-tai-lap/ket-qua-tai-lap-chb24.md) · [Thử nghiệm rò rỉ trên 8 ca](../results/02_leakage_probes/chb01_08/summary.md).
- [Kiểm kê nhãn CHB-MIT và Helsinki](03-tai-lap/kiem-ke-nhan-chb-va-helsinki.md) · [Thử nghiệm ban đầu trên chb01](03-tai-lap/p1-thu-nghiem-nhi-phan-chb01.md).
- [Câu hỏi gửi tác giả](03-tai-lap/cau-hoi-gui-tac-gia.md) · [Phản hồi và giả định tái lập](author-reply.md) · [Ma trận nhầm lẫn tác giả gửi](author-confusion-matrix.png).

## 99 · Lưu trữ

Các bản sau ghi lại quyết định tại thời điểm viết. Khi có khác biệt, dùng quy trình và kết quả ở mục 02.

- [Nhật ký đến ngày 18/12/2026](99-luu-tru/nhat-ky-nghien-cuu-den-18-12-2026.md)
- [Nhật ký benchmark 76 cơn và các đợt ablation](99-luu-tru/nhat-ky-benchmark-76-con-va-ablation.md)
- [Đánh giá đóng góp trước ablation](99-luu-tru/danh-gia-dong-gop-truoc-ablation.md)
