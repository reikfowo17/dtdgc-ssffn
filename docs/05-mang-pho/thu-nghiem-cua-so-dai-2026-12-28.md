# Cửa sổ dài và độ nhịp cho trẻ sơ sinh

28/12/2026, 05:20. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/window_length_study.py`.

## 1. Vì sao thử

- [Hogan và cộng sự](https://arxiv.org/html/2405.09911v1) dùng cửa sổ 16 giây. Bản nhỏ nhất của họ có 38,7 nghìn tham số và đạt AUC gộp 0,98 trên Helsinki. Họ train từ 202 bé ở nơi khác và chỉ chấm các giây cả ba người đọc đồng ý.
- Các mạng của ta nhìn 1 đến 2 giây và đạt AUC gộp khoảng 0,70–0,72.
- Đã kiểm tra nhãn của ta: điểm khớp nhãn tốt nhất ở độ trễ 0 giây, và không thấy dấu hiệu lẫn nhãn giữa các bé. Thêm nhãn cũng không giúp.
- Cơn ở trẻ sơ sinh thường chậm và đều nhịp. Cửa sổ 2 giây chỉ phân biệt được khoảng 0,5–1 Hz, nên không thấy được đỉnh phổ hẹp.

## 2. Các bản

Cùng mạng phổ nhỏ không nền, cùng nhãn 128 giây, 30 epoch, lật trái-phải, seed 7, 11, 23. Chỉ dùng tín hiệu quá khứ. Helsinki chia 10 nhóm bé, CHB-MIT bỏ từng người.

| Bản | Đầu vào mỗi kênh | Tách ảnh hưởng của |
|---|---|---|
| `plain` | Năng lượng 10 dải, hai cửa sổ 2 giây | Mốc |
| `long` | Thêm năng lượng 10 dải trên 16 giây | Cửa sổ dài |
| `tone` | Thêm độ nhọn của phổ 16 giây trong từng dải: log(đỉnh / trung bình) | Độ nhịp |
| `tone_pool` | Như `tone`, dùng chung bộ xử lý cho mọi kênh rồi lấy lớn nhất và trung bình | Cơn khu trú ở kênh bất kỳ |

## 3. Quy tắc

- Số chính: S trên 46 bé Helsinki, `tone` − `plain`.
- **Đáng đi tiếp** nếu S tăng ít nhất 3 điểm, tăng ở ít nhất 2/3 seed và AUROC không giảm. **Nói chắc** chỉ khi khoảng 95% theo người không chứa 0.
- `long` và `tone_pool` là phép phụ, đọc cùng mức.
- CHB-MIT là phép kiểm tra không gây hại: đạt nếu S giảm không quá 2 điểm.
- Chạy một lần. Không chỉnh độ dài cửa sổ hay dải tần sau khi thấy số.
- Đây là lần nhìn thứ tư vào Helsinki trong đêm, nên kết quả tốt vẫn phải kiểm lại trên Siena hoặc bộ khác trước khi đưa vào bài.

## 4. Kết quả trên Helsinki

46 bé, 3 seed. Số: `results/spectral/window_length/helsinki/`. `plain` trùng mốc đã có (43,2/71,3).

| Bản | Tham số | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `plain` | 9.657 | 43,2 | 42,8 | 0,83 | 71,3 |
| `long` | 9.837 | 42,3 | 42,4 | 0,88 | 71,6 |
| `tone` | 10.017 | 43,4 | 42,3 | 0,79 | 71,5 |
| `tone_pool` | **1.825** | **45,8** | **45,1** | 0,91 | **72,2** |

| Phép so | Chênh S theo seed | Chênh S (95%) | Chênh AUROC (95%) | Mức |
|---|---|---|---|---|
| `tone` − `plain` (chính) | 1,1; 2,5; −2,9 | +0,2 (−4,8 đến 5,3) | +0,3 (−2,9 đến 3,4) | Không đạt |
| `long` − `plain` | −0,8; 0,4; −2,3 | −0,9 (−5,9 đến 4,1) | +0,3 (−1,7 đến 2,3) | Không đạt |
| `tone_pool` − `plain` | 1,2; 2,2; 4,3 | +2,6 (−1,7 đến 6,9) | +0,9 (−2,6 đến 4,5) | Không đạt (dưới 3 điểm) |

- **Giả thuyết ở mục 1 sai với đặc trưng phổ:** cửa sổ 16 giây và độ nhọn phổ không giúp.
- Dùng chung bộ xử lý cho mọi kênh rồi gộp lại đạt ngang mốc với ít tham số hơn 5 lần. Chưa đủ để nói tốt hơn.

## 5. Phép thử tiếp: sóng thô 16 giây và vùng chấm (viết 05:50, trước khi có số)

Mã: `scripts/spectral/raw_window_study.py`. Hai khác biệt còn lại với các bài trẻ sơ sinh:

1. **Mạng học từ sóng thô.** `raw16`: 16 giây quá khứ ở 32 Hz, một mạng tích chập nhỏ dùng chung cho mọi kênh, lấy lớn nhất qua các kênh. Nhãn 128 giây như mốc, 8 epoch, 3 seed. Để kịp chạy trên CPU, cả `raw16` và `plain` trong phép này chia 5 nhóm bé thay vì 10. Số epoch và số nhóm chốt theo tốc độ đo được, trước khi có điểm nào.
2. **Vùng chấm.** Ta chỉ chấm sau cơn đầu, trên 46 bé. Các bài kia chấm toàn bộ bản ghi của 79 bé. `plain` và `raw16` được cho điểm trên mọi giây, vẫn bởi mô hình chưa từng thấy bé đó, rồi so AUC gộp ở hai vùng.

Quy tắc:

- `raw16` − `plain` trên S của 46 bé: **đáng đi tiếp** khi tăng ít nhất 3 điểm, ở ít nhất 2/3 seed, AUROC không giảm; **nói chắc** chỉ khi khoảng 95% không chứa 0.
- Vùng chấm là phép mô tả: báo chênh AUC gộp giữa toàn bản ghi và phần sau cơn đầu, theo nhãn đa số và nhãn cả ba đồng ý, làm mượt 32 giây. Không dùng để chọn mô hình.
- Chạy một lần, không chỉnh.

## 6. Kết quả: sóng thô 16 giây

46 bé, 3 seed, 5 nhóm bé. Số: `results/spectral/window_length/helsinki_raw/`.

| Bản | Tham số | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `plain` | 9.657 | 42,7 | 41,6 | 0,88 | 71,2 |
| `raw16` | 19.385 | 44,4 | 44,0 | 0,95 | 72,1 |

`raw16` − `plain`: theo seed −1,5; 6,3; 0,2; trung bình +1,7 (−6,1 đến 9,5), 18 bé tăng, 18 bé giảm. **Không đạt** (dưới 3 điểm).

## 7. Kết quả: vùng chấm

Trung bình 3 seed, làm mượt 32 giây.

| Mạng | Vùng chấm | Nhãn | AUC gộp | AUC trung bình theo bé | AUC trung vị theo bé | Số bé có cơn |
|---|---|---|---:|---:|---:|---:|
| `plain` | Sau cơn đầu | Đa số | 0,663 | 0,751 | 0,763 | 46 |
| `plain` | Toàn bản ghi | Đa số | 0,690 | 0,768 | 0,769 | 46 |
| `plain` | Toàn bản ghi | Cả ba đồng ý | 0,720 | 0,811 | 0,851 | 39 |
| `raw16` | Sau cơn đầu | Đa số | 0,760 | 0,714 | 0,758 | 46 |
| `raw16` | Toàn bản ghi | Đa số | 0,776 | 0,734 | 0,765 | 46 |
| `raw16` | Toàn bản ghi | Cả ba đồng ý | **0,807** | 0,770 | 0,813 | 39 |

- Chấm trên toàn bản ghi thay vì sau cơn đầu chỉ thêm khoảng 0,02–0,03. Phần test của ta không khó bất thường.
- Nhãn cả ba đồng ý thêm khoảng 0,03. Khi đó còn 39 bé có cơn, đúng số bé các bài kia dùng.
- `raw16` có AUC gộp cao hơn `plain` khoảng 0,10 nhưng AUC theo bé thấp hơn và S ngang nhau. **AUC gộp và AUC theo bé xếp hai mạng ngược nhau**, nên bài phải nói rõ dùng loại nào.
- Với cách chấm giống các bài kia, ta đạt 0,72–0,81 so với khoảng 0,96–0,98. **Cửa sổ, đầu vào thô, vùng chấm và nhãn đều chưa giải thích hết.** Các khác biệt chưa thử: lượng nhãn và số bước train lớn hơn nhiều với sóng thô, nhãn riêng từng kênh, đặc trưng thiết kế riêng cho trẻ sơ sinh của SVM.

## 8. Kết quả trên CHB-MIT

23 người, 3 seed. Số: `results/spectral/window_length/chb/`.

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây | Chênh S so với `plain` (95%) |
|---|---:|---:|---:|---:|---|
| `plain` | 71,8 | **74,8** | 1,02 | 86,8 | |
| `long` | 71,2 | 71,1 | 0,94 | 86,0 | −0,6 (−4,2 đến 2,9) |
| `tone` | **72,7** | 72,8 | 0,94 | **87,1** | +0,9 (−4,1 đến 5,9) |
| `tone_pool` | 66,6 | 65,9 | 0,94 | 83,0 | −5,2 (−14,2 đến 3,8) |

- `long` và `tone` không gây hại, cũng không giúp.
- `tone_pool` không đạt điều kiện "không gây hại" (giảm quá 2 điểm). Mạng 1.825 tham số ngang mốc trên Helsinki nhưng kém trên CHB-MIT.

**Kết luận của cả thử nghiệm:** không bản nào được đi tiếp.
