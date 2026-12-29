# Mạng phổ train theo đúng công thức của DTDGC

29/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/matched_recipe_study.py`.

## 1. Câu hỏi

Với số đã có, mạng phổ hơn DTDGC trên Helsinki (seed 7: 44,1 so với 34,1; chênh +10,0, khoảng 95% từ 3,9 đến 16,2) và ngang trên CHB-MIT (+1,2; −7,0 đến 9,3). Nhưng hai mạng được train khác nhau. Phần hơn trên Helsinki đến từ kiến trúc hay từ cách train?

DTDGC giữ nguyên kết quả đã có. Mạng phổ không nền được train lại theo công thức của benchmark.

## 2. Các bản

| Bản | Epoch | Batch | Tối ưu | Trọng số lớp cơn | Lật kênh | Cắt gradient |
|---|---:|---:|---|---|---|---|
| `bench` (công thức của DTDGC) | 15 | 32 | Adam, 0,001 cố định | Không | Không | Không |
| `ours` (công thức cũ của mạng phổ) | 30 | 64 | AdamW + OneCycle, đỉnh 0,002 | Có | Có | 1,0 |

Cả hai bỏ từng người ra trên CHB-MIT (23 người) và Helsinki (79 bé), seed 7, 11, 23, cùng luật chọn giây có nhãn. Trên Helsinki, `ours` với 79 nhóm còn cho biết việc chia 10 nhóm trước đây có ảnh hưởng không.

Còn khác: DTDGC nhìn 1 giây ở 256 Hz, mạng phổ nhìn khoảng 2,5 giây ở 128 Hz. Đó là một phần của kiến trúc nên giữ nguyên.

## 3. Quy tắc

- **Số chính:** S của `bench` trừ S của DTDGC trên Helsinki, cùng seed 7, bắt cặp theo 46 bé.
- **Lợi thế không do công thức train** nếu khoảng 95% của số chính nằm trên 0.
- **Lợi thế do công thức train** nếu số chính dưới 3 điểm.
- Giữa hai mức đó: chưa kết luận.
- Trên CHB-MIT so trung bình 3 seed. Chỉ được viết "mạng phổ tốt hơn DTDGC" không kèm tên bộ dữ liệu khi khoảng 95% nằm trên 0 ở **cả hai** bộ.
- Hai bộ này đã được xem nhiều lần, nên kết quả tốt vẫn cần xác nhận trên bộ chưa xem.

## 4. Kết quả

S trung bình theo người. Số: `results/spectral/matched_recipe/`; bảng so tính bằng `scripts/spectral/matched_recipe_report.py`.

| Mạng | CHB-MIT, 3 seed | Helsinki, 3 seed | Helsinki, seed 7 |
|---|---:|---:|---:|
| DTDGC (benchmark) | 70,7 | | 34,1 |
| Mạng phổ, `bench` | **71,8** | 40,4 | 41,0 |
| Mạng phổ, `ours` | **71,8** | **43,9** | **43,1** |

| Phép so | Chênh S (khoảng 95%) | Người tăng / giảm |
|---|---|---:|
| **Số chính:** `bench` − DTDGC, Helsinki, seed 7 | **+6,9 (−1,0 đến 14,7)** | 23 / 7 |
| `bench` − DTDGC, CHB-MIT | +1,1 (−5,7 đến 7,9) | 7 / 9 |
| `ours` − DTDGC, Helsinki, seed 7 | +9,0 (2,6 đến 15,3) | 21 / 8 |
| `bench` − `ours`, CHB-MIT | 0,0 (−4,5 đến 4,5) | |
| `bench` − `ours`, Helsinki | −3,5 (−7,4 đến 0,4) | |

So với các baseline khác của benchmark, cùng công thức `bench`:

| Baseline | CHB-MIT | Helsinki |
|---|---|---|
| DTDGC-Lite | +11,3 (−1,7 đến 24,3) | **+9,2 (3,7 đến 14,6)** |
| EEGNet | −0,4 (−8,6 đến 7,8) | +9,4 (−0,4 đến 19,2) |
| DeepConvNet | −1,8 (−11,1 đến 7,6) | **+13,7 (5,1 đến 22,2)**, 2 seed |
| TCN | −2,1 (−10,7 đến 6,5) | +5,3 (−2,9 đến 13,4) |

## 5. Đọc kết quả

- **Theo quy tắc: chưa kết luận.** Khi train giống DTDGC, mạng phổ vẫn hơn trên Helsinki 6,9 điểm, nhưng khoảng 95% còn chạm 0.
- Công thức train giải thích một phần: trên Helsinki, bỏ công thức riêng làm S giảm 3,5 điểm. Trên CHB-MIT công thức không tạo khác biệt.
- Cách chia 10 nhóm trước đây không làm đẹp số: chia bỏ từng bé cho 43,9, chia 10 nhóm cho 43,2.
- **CHB-MIT: ngang mọi baseline.** Chưa được viết "mạng phổ tốt hơn DTDGC".
- Được viết: mạng nhỏ hơn DTDGC khoảng 146 lần, không thấy kém hơn trên hai bộ, và có xu hướng tốt hơn trên trẻ sơ sinh. "Không thấy kém" không phải là "đã chứng minh tương đương".
- Muốn chốt: chạy DTDGC seed 11 và 23 trên Helsinki, hiện chỉ có seed 7.
