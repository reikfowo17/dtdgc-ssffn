# Lượng nhãn để học và người mới

28/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/label_budget_study.py`.

## 1. Câu hỏi

Benchmark cho học tối đa 128 giây nền và 128 giây cơn mỗi ca, lấy từ phần trước hết cơn đầu. Các bài Helsinki dùng đủ nhãn báo AUC trên 0,9, còn các mạng của ta ở người mới khoảng 0,66–0,70. Hỏi:

1. Điểm thấp ở người mới có phải do lượng nhãn không?
2. Khi có nhiều nhãn, khối nền bệnh nhân còn ích không?

## 2. Các bản

Mạng phổ nhỏ, 30 epoch, lật trái-phải, seed 7, 11, 23. Phần test, cách chấm và cách chia người không đổi. Người test không bao giờ góp nhãn.

| Bản | Lấy nhãn ở đâu trong mỗi người train | Tối đa mỗi lớp |
|---|---|---:|
| `p128` | Trước hết cơn đầu | 128 giây (mốc, như benchmark) |
| `p128_long` | Như trên, train số bước bằng `a512` | 128 giây |
| `a128` | Cả bản ghi | 128 giây |
| `a512` | Cả bản ghi | 512 giây |
| `a2048` | Cả bản ghi | 2.048 giây |
| `plain_a2048` | Như `a2048`, mạng không có nền | 2.048 giây |

`a128` tách ảnh hưởng của **đa dạng** nhãn khỏi **số lượng**; `p128_long` tách ảnh hưởng của số bước train.

## 3. Quy tắc

- Số chính S, số phụ AUROC 10 giây, trên CHB-MIT và Helsinki.
- **Nhãn là điểm nghẽn** trên một bộ dữ liệu khi `a2048` − `p128` có S tăng ít nhất 3 điểm, tăng ở ít nhất 2/3 seed và AUROC không giảm. Chỉ nói chắc khi khoảng 95% theo người không chứa 0.
- **Khối nền còn ích khi đủ nhãn** nếu `a2048` − `plain_a2048` có S dương ở ít nhất 2/3 seed và AUROC tăng.
- Đây là phép tìm nguyên nhân, không phải cách chọn mô hình. Không đổi giao thức benchmark dựa vào kết quả này nếu người dùng chưa quyết định.

## 4. Kết quả trên CHB-MIT

23 người, 3 seed. Số: `results/spectral/label_budget/chb/`.

| Bản | S dev | S xác nhận | S chung | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `p128` | 87,8 | 66,0 | 77,4 | 77,5 | 0,97 | 91,1 |
| `p128_long` | 86,7 | 66,0 | 76,8 | 77,9 | 0,99 | 90,6 |
| `a128` | 88,6 | 72,5 | 80,9 | 81,5 | 0,97 | **94,0** |
| `a512` | **91,3** | **74,7** | **83,4** | **84,1** | 0,97 | 93,8 |
| `a2048` | 89,7 | 73,9 | 82,1 | 82,6 | 0,95 | 93,5 |
| `plain_a2048` | 86,6 | 68,6 | 78,0 | 78,4 | 0,93 | 88,7 |

| Phép so | Chênh S theo seed | Chênh S (95%) | Người tăng / giảm | Chênh AUROC (95%) |
|---|---|---|---:|---|
| `a2048` − `p128` (chính) | 3,3; 4,8; 6,3 | **+4,8 (1,4 đến 8,1)** | 10 / 0 | +2,4 (−0,3 đến 5,1) |
| `a512` − `p128` | 5,6; 6,4; 6,0 | +6,0 (2,0 đến 10,0) | 11 / 1 | +2,7 (0,0 đến 5,5) |
| `a128` − `p128` (chỉ đa dạng hơn) | 1,6; 4,3; 4,8 | +3,6 (0,3 đến 6,9) | 7 / 5 | +2,9 (0,0 đến 5,7) |
| `p128_long` − `p128` (chỉ train lâu hơn) | 0,2; −1,2; −0,7 | −0,6 (−1,6 đến 0,4) | 3 / 7 | −0,5 (−2,2 đến 1,2) |
| `a2048` − `plain_a2048` (khối nền) | 4,6; 3,5; 4,5 | +4,2 (−0,2 đến 8,5) | 8 / 3 | +4,8 (−1,6 đến 11,2) |

- **Theo quy tắc: nhãn là điểm nghẽn trên CHB-MIT**, và khoảng 95% không chứa 0.
- Phần lớn mức tăng đến từ **nhãn đa dạng hơn** (cùng 128 giây nhưng lấy từ cả bản ghi), không phải từ việc train lâu hơn.
- Từ 512 lên 2.048 giây không tăng thêm.
- Trên CHB-MIT, "cả bản ghi" nghĩa là từ tệp đầu tiên có cơn trở đi, đúng phần dữ liệu mà benchmark giữ lại.
- Theo quy tắc, khối nền vẫn còn ích khi đủ nhãn trên bộ này, dù khoảng tin cậy còn chạm 0.
- Mức tăng này lớn hơn mọi thay đổi kiến trúc đã thử đêm 27 và 28/12 so với cùng mốc.

## 5. EEGNet có hưởng lợi như vậy không (viết 04:50, trước khi có số)

`eegnet` với `p128` và `a512`, CHB-MIT, 3 seed, chia 6 nhóm người như vòng thử khối ngày 27/12 vì bỏ từng người thì quá lâu trên CPU. Chỉ so hai bản này với nhau.

- **Lợi ích của nhãn không riêng cho mạng phổ** nếu S của `a512` hơn `p128` ở ít nhất 2/3 seed và S trung bình tăng ít nhất 3 điểm. Chỉ nói chắc khi khoảng 95% không chứa 0.
- Các bản dừng giữa chừng không được báo cáo như kết quả.

## 6. Kết quả trên Helsinki

Test 46 bé có cơn ở phần sau, train từ 79 bé, 3 seed. Số: `results/spectral/label_budget/helsinki/`. `p128` trùng mốc đã có (35,1/68,9).

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|
| `p128` | 35,1 | 34,4 | 0,95 | 68,9 |
| `p128_long` | 32,5 | 32,8 | 0,97 | 68,0 |
| `a128` | 31,4 | 31,7 | 0,97 | 68,3 |
| `a512` | 27,7 | 26,9 | 1,02 | 66,5 |
| `a2048` | 28,3 | 28,1 | 0,95 | 67,7 |
| `plain_a2048` | **36,8** | **34,8** | 0,73 | **70,0** |

| Phép so | Chênh S theo seed | Chênh S (95%) | Bé tăng / giảm | Chênh AUROC (95%) |
|---|---|---|---:|---|
| `a2048` − `p128` (chính) | −6,1; −8,6; −5,6 | **−6,8 (−12,2 đến −1,3)** | 10 / 24 | −1,3 (−4,5 đến 2,0) |
| `a512` − `p128` | −6,6; −6,8; −8,8 | −7,4 (−12,6 đến −2,2) | 11 / 24 | −2,4 (−6,2 đến 1,3) |
| `a128` − `p128` | −3,6; −5,0; −2,6 | −3,7 (−8,4 đến 1,0) | 12 / 21 | −0,6 (−4,3 đến 3,1) |
| `a2048` − `plain_a2048` (khối nền) | −7,8; −11,2; −6,3 | **−8,4 (−14,0 đến −2,8)** | 8 / 26 | −2,3 (−6,4 đến 1,9) |

- **Theo quy tắc: nhãn không phải điểm nghẽn trên Helsinki.** Thêm nhãn còn làm S giảm.
- **Khối nền có hại trên Helsinki cả khi đủ nhãn.** Kết luận "không lặp lại" ở thử nghiệm khối nền không phải do thiếu nhãn.
- Vì vậy thiếu nhãn không giải thích được khoảng cách tới các bài Helsinki báo AUC trên 0,9. Các khác biệt còn lại (cách tính AUC, cách chọn nhãn đồng thuận, độ dài cửa sổ, mạng) chưa được tách ra.

### Kiểm tra sau khi thấy số

Điểm từng giây, trước làm mượt, trung bình 3 seed:

| Bản | AUC gộp mọi bé | AUC trung bình theo bé | Độ nhạy từng giây ở ngưỡng 99% nền của chính bé | Độ lệch giữa các bé của mức 99% nền |
|---|---:|---:|---:|---:|
| `p128` | 0,694 | 0,675 | 13,2% | 1,11 |
| `a512` | 0,702 | 0,670 | 14,0% | 1,22 |
| `a2048` | 0,723 | 0,668 | 14,6% | 1,61 |
| `plain_a2048` | 0,713 | 0,688 | 17,1% | 0,75 |

Với ngưỡng riêng của từng bé, thêm nhãn không làm kém đi. Mức nền của các bé lại lệch nhau nhiều hơn, nên một phần điểm giảm có thể đến từ việc mang ngưỡng sang bé khác. Đây là gợi ý, chưa phải chứng minh.

### Đọc chung hai bộ

Tăng nhãn giúp trên CHB-MIT (+4,8) và hại trên Helsinki (−6,8). Không được viết "thêm nhãn cải thiện người mới" như một kết luận chung.

## 7. Kết quả EEGNet trên CHB-MIT (theo quy tắc mục 5)

23 người, 3 seed, 6 nhóm người. `p128` ra 71,2, khớp mốc EEGNet 71,1 của vòng thử khối ngày 27/12.

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|
| `eegnet`, `p128` | 71,2 | 71,1 | 1,02 | 87,7 |
| `eegnet`, `a512` | **75,5** | **74,7** | 1,09 | **89,6** |

Chênh S theo seed 5,2; 4,2; 3,7. Trung bình **+4,4 (0,8 đến 8,0)**, 10 người tăng, 2 người giảm. AUROC +1,9 (0,1 đến 3,7).

**Đạt quy tắc, khoảng 95% không chứa 0.** Trên CHB-MIT, thêm nhãn từ người khác giúp cả mạng phổ lẫn EEGNet. Vì EEGNet cũng tăng, đây là tính chất của giao thức và bộ dữ liệu, không phải lợi thế riêng của kiến trúc nào.
