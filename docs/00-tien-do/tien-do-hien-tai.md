# Tiến độ hiện tại

Cập nhật 28/12/2026. Trang này luôn ghi trạng thái mới nhất; khi có thay đổi thì sửa thẳng ở đây.

## Mục tiêu

Đề xuất một **kiến trúc cải tiến dựa trên DTDGC-SSFFN** và gửi tạp chí. Chưa chọn tạp chí. Phép thử chính là phát hiện cơn trên **người mới** (CP), EEG liên tục.

## Kết quả chính trên người mới

**S** là độ nhạy trung bình theo người ở 0,5, 1 và 2 báo giả/giờ, sau W-EWMA. Mọi số là trung bình 3 seed, trừ chỗ có ghi chú.

### Benchmark chính

| Mạng | Tham số | S trên CHB-MIT (23 người) | S trên Helsinki (46 bé có cơn) |
|---|---:|---:|---:|
| DTDGC (paper gốc, bản cài lại) | 1.414.821 | 70,7 | 34,1 (chỉ seed 7) |
| DTDGC-Lite | 372.745 | 60,5 | 31,2 |
| EEGNet | 1.650 | 72,2 | 31,0 |
| DeepConvNet | 275.577 | 73,6 | 26,4 (seed 7 và 11) |
| TCN | 150.978 | **73,9** | **35,2** |

Nguồn: `results/comparison/pilots/score_context/` (CHB-MIT, phần `ewma`) và `results/spectral/helsinki_background/bench_*.json` (Helsinki).

### Mạng phổ

| Bộ dữ liệu | Cách chia | Không nền | Có nền | EEGNet để so |
|---|---|---:|---:|---:|
| CHB-MIT, 23 người | Bỏ từng người | 71,8 | **77,4** | 72,2 (benchmark) |
| Helsinki, 46 bé có cơn | 10 nhóm bé | **43,2** | 35,1 | 31,0 (benchmark, bỏ từng bé) |
| Siena, 14 người | Bỏ từng người | **73,9** | 71,7 | 53,2 (benchmark), 63,4 (30 epoch như mạng phổ) |

Hai bản mạng phổ trong một dòng dùng cùng cách train và cách chia. EEGNet của benchmark dùng cách train khác, và trên Helsinki còn khác cách chia. Chi tiết và khoảng tin cậy ở [mô tả mạng phổ](../05-mang-pho/kien-truc-mang-pho.md).

## Đọc kết quả

- **Lite nhẹ hơn nhưng phát hiện cơn kém hơn bản gốc** trên CHB-MIT. Nó tăng AUROC theo cửa sổ, nhưng mức tăng đó không chuyển thành độ nhạy.
- **Mạng phổ không nền** nhỏ hơn bản gốc khoảng 146 lần. Nó hơn EEGNet của benchmark trên Helsinki và Siena, và ngang EEGNet trên CHB-MIT.
- **Khối nền bệnh nhân** không ổn định: giúp trên CHB-MIT (+5,5; khoảng 95% từ 1,1 đến 10,0), có hại trên Helsinki (−8,1), không giúp trên Siena.
- **Chưa có bản nào thắng chắc mọi baseline** trên cả ba bộ.

## Đã thử và dừng

- **Trên DTDGC và Lite:** phổ log, bỏ LayerNorm, chọn nền khó, đường tắt 1 giây, nhúng tích chập, căn chỉnh Euclid, đổi biên độ ngẫu nhiên.
- **Trên mạng phổ:** đồ thị động, attention giữa kênh, làm sạch nền, cửa sổ 16 giây, ngữ cảnh 10 và 31 giây.
- **Hướng khác:** cổng kiểu SARON, ngữ cảnh dài đặt sau điểm số, foundation model đóng băng.

## Benchmark còn thiếu

| Việc | Còn lại |
|---|---|
| Helsinki, DeepConvNet seed 23 | 55 trên 79 bản ghi |
| Helsinki, DTDGC seed 11 và 23 | 79 bản ghi mỗi seed |

CHB-MIT đã đủ 24 ca và 3 seed cho cả tám mạng. Hiện không có lượt nào đang chạy. Quota GPU Kaggle làm mới ngày 02/01/2027.

## Việc tiếp theo

1. **Chốt kiến trúc đề xuất.** Ý tưởng đang xét là một cổng tự học khi nào nên tin nền của bệnh nhân. Chưa kiểm tra tính mới và chưa chạy.
2. **So cùng một cách train** giữa kiến trúc đề xuất, DTDGC, EEGNet, DeepConvNet và TCN.
3. **Xác nhận trên bộ dữ liệu chưa xem.** CHB-MIT, Helsinki và Siena đều đã được nhìn. TUSZ là ứng viên.
4. **Chọn tạp chí** và viết lại bản thảo theo mục tiêu mới. Bản thảo hiện vẫn theo hướng đánh giá lại.
5. **Trả lời [nhận xét của GVHD](../07-ban-thao/nhan-xet-gvhd-2026-12-26.docx):** chọn ngưỡng lồng trong từng fold, đường FROC, thêm baseline mới.
