# Tiến độ hiện tại

Cập nhật 29/12/2026. Trang này luôn ghi trạng thái mới nhất; khi có thay đổi thì sửa thẳng ở đây.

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

### Ứng viên kiến trúc: mạng ba nhánh `tri` (số tạm)

29.547 tham số. Ba nhánh cùng nhìn từng kênh: phổ, thay đổi so với nền của chính người đó, và độ lặp lại của dạng sóng trong 16 giây. Mô tả và mã: [kiến trúc `tri`](../05-mang-pho/kien-truc-tri.md). Mọi bảng: [tri_summary.md](../../results/spectral/tri_summary.md).

| Bộ dữ liệu | `tri`, train như DTDGC | `tri`, công thức riêng | Hơn DTDGC khi train giống nhau (khoảng 95%) |
|---|---:|---:|---|
| CHB-MIT | **77,6** | **78,3** | **+7,0 (0,6 đến 13,3)** |
| Helsinki | **45,0** | **48,1** | **+10,0 (1,4 đến 18,6)**, DTDGC mới có seed 7 |
| Siena | chưa chạy | 75,1 | chưa có DTDGC; hơn mạng phổ +1,2 (−10,8 đến 13,2), chưa chắc |

**Chuẩn hóa điểm số của `tri`** ([chi tiết](../05-mang-pho/ket-hop-chuan-hoa-2026-12-29.md)). Các số ở trên đều dùng W-EWMA.

| Cách | CHB-MIT | Helsinki |
|---|---:|---:|
| Không chuẩn hóa | 63,8 | 41,9 |
| **W-EWMA, đang dùng** | **77,6** | 45,0 |
| Cổng SARON của GVHD, một bộ tham số | 72,9 | **46,7** |
| Mức trần, biết trước chỗ có cơn | 80,5 | 49,8 |

**Gắn hai nhánh mới vào chính DTDGC** ([chi tiết](../05-mang-pho/thu-nghiem-gan-vao-dtdgc-2026-12-29.md)):

- Gộp trên điểm đã lưu: CHB-MIT 70,7 → 77,8 (+7,1; 1,5 đến 12,7), Helsinki 34,1 → 48,6 (+14,5; 6,9 đến 22,2; một seed). Riêng hai nhánh mới đã đạt 75,9 và 48,9, nên phần tốt đến chủ yếu từ chúng.
- Train chung, CHB-MIT seed 7, chia 10 nhóm: 69,3 → 75,4 (+6,2; 1,5 đến 10,8). Chưa kết luận trước khi đủ 3 seed trên cả hai bộ.

**Nested validation, chạy thử trên Siena, seed 7** ([chi tiết](../02-benchmark/nested-validation-2026-12-29.md)): `tri` 77,3, EEGNet 63,7, chênh +13,6 (−0,6 đến 27,9). Chưa kết luận mạng nào thắng. Ngưỡng kiểu cũ không làm S cao giả trong lượt này.

**Nested validation, lượt đủ:** mới có `tri`, seed 7: S là 74,4 trên CHB-MIT và 43,1 trên Helsinki, so với 73,6 và 42,3 khi chấm kiểu cũ trên cùng các mạng. Chưa có baseline nào để so.

### Mạng phổ (một nhánh)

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
- **Mạng ba nhánh `tri` hơn DTDGC trên cả CHB-MIT và Helsinki** khi train cùng công thức. Trên Helsinki nó hơn rõ cả năm mạng benchmark; trên CHB-MIT nó cao nhất nhưng chưa hơn chắc EEGNet, DeepConvNet và TCN.
- **Mỗi bộ cần một loại thông tin:** bỏ nhánh nền làm CHB-MIT giảm 7,0; bỏ nhánh lặp lại làm Helsinki giảm 10,5. Nhánh phổ tuyệt đối chưa thấy ích lợi; [thay nó bằng sóng thô](../05-mang-pho/thu-nghiem-nhanh-song-tho-2026-12-29.md) cũng không đổi điểm.
- **Chưa có bản nào thắng chắc mọi baseline** trên cả ba bộ. CHB-MIT và Helsinki đã dùng khi thiết kế `tri`; Siena chưa xác nhận phần hơn so với mạng phổ.

## Đã thử và dừng

- **Trên DTDGC và Lite:** phổ log, bỏ LayerNorm, chọn nền khó, đường tắt 1 giây, nhúng tích chập, căn chỉnh Euclid, đổi biên độ ngẫu nhiên.
- **Trên mạng phổ:** đồ thị động, attention giữa kênh, làm sạch nền, cửa sổ 16 giây, ngữ cảnh 10 và 31 giây, cổng chọn giữa bản có nền và không nền (dừng trước khi train), hàm mất mát theo cơn.
- **Hướng khác:** ngữ cảnh dài đặt sau điểm số, foundation model đóng băng.

**Mở lại:** cổng SARON. Lần dừng ngày 27/12 chỉ dựa trên CHB-MIT; trên Helsinki mức trần còn cách 4,7 điểm. Bộ tham số hiện tại hại CHB-MIT (−4,8) nên chưa dùng.

## Benchmark còn thiếu

| Việc | Còn lại |
|---|---|
| Helsinki, DeepConvNet seed 23 | 55 trên 79 bản ghi |
| Helsinki, DTDGC seed 11 và 23 | 79 bản ghi mỗi seed |

CHB-MIT đã đủ 24 ca và 3 seed cho cả tám mạng. Các phần thiếu này cần GPU; quota Kaggle làm mới ngày 02/01/2027.

## Đang chạy trên Kaggle (29/12, 22:20)

| Lượt | Trạng thái |
|---|---|
| Một `tri` chung cho ba bộ, và các bản bỏ nhánh | Đang chạy |
| EEGNet chung cho ba bộ | Xếp hàng |
| Nested seed 7: `tri` trên cả hai bộ | Xong |
| Nested seed 7: EEGNet trên cả hai bộ | Đang chạy |
| Nested seed 7: DeepConvNet, TCN | Xếp hàng trên hai acc CPU, chỗ nào trống trước thì vào trước |
| Nested seed 7: DTDGC trên Helsinki, GPU | Xếp hàng trên acc còn quota GPU |
| Nested seed 7: DTDGC trên CHB-MIT, GPU | Đã đóng gói, đẩy sau khi biết Helsinki tốn bao nhiêu giờ |
| Train chung DTDGC: seed 11 (trừ `joint` Helsinki) và seed 23 của Helsinki | Đang chạy |
| Train chung DTDGC: chạy bù các nhóm Helsinki bị cắt ở 12 giờ, seed 23 của CHB-MIT | Xếp hàng |

Hàng đợi chỉ đẩy lượt mới khi máy này còn mở ứng dụng.

## Nhận xét của GVHD: đã làm tới đâu

Theo [file nhận xét](../07-ban-thao/nhan-xet-gvhd-2026-12-26.docx).

| Yêu cầu | Trạng thái |
|---|---|
| Ngưỡng trong miền logit, trung bình theo người | Xong |
| Chọn ngưỡng và công thức train lồng trong từng fold | Đang chạy lượt đủ |
| Chuẩn hóa có cổng (SARON) | Mới thử một bộ tham số, chưa chọn trong fold |
| Đường FROC | Có 0,25 đến 4 báo giả/giờ; thiếu 0,1 và 0,2 |
| Giải thích Helsinki | Mới xét tỉ lệ thời gian có cơn; thiếu độ dài bản ghi, độ trôi điểm số, độ dài cơn |
| Đủ seed trên Helsinki | Thiếu DTDGC seed 11, 23 và 55 bản ghi của DeepConvNet seed 23 |
| Nguyên nhân chênh khi tái lập | Đã thấy ảnh hưởng của cách chia; các nguyên nhân khác chưa tách |
| Chi phí tính toán | Có tham số và thời gian; thiếu FLOPs và RAM |
| So nhiều lần | Holm đã chốt cho lượt nested |
| F1 theo cơn, độ trễ, thời gian báo động, độ nhạy theo độ dài cơn cho `tri` | Chưa làm |
| Ít nhất hai baseline mới | Chưa có; mới thử CBraMod đóng băng |
| Độ nhạy với dung sai, gộp báo động, thời gian khởi tạo | Chưa làm |

## Việc tiếp theo

1. **Phân tích trên điểm đã lưu, không cần train:** FROC ở 0,1 và 0,2; F1 theo cơn, độ trễ, thời gian báo động; độ nhạy theo độ dài cơn; ảnh hưởng của dung sai và thời gian khởi tạo; bốn yếu tố giải thích Helsinki.
2. **Thêm baseline Temko 2013**, có sẵn chuẩn hóa theo nền người bệnh.
3. **Thu lượt nested seed 7**, chấm theo quy tắc đã viết trước, rồi chạy seed 11 và 23.
4. **Chọn tham số SARON trong fold** trên điểm nested. Viết quy tắc trước.
5. **Một bộ trọng số cho cả ba bộ dữ liệu:** kiểm tra `tri` có phải mạng phát hiện cơn chung không ([quy tắc đã viết trước, đang chạy](../05-mang-pho/thu-nghiem-mot-mang-ba-bo-2026-12-29.md)).
6. **Thu lượt train chung**, rồi quyết định bài dùng `tri` hay DTDGC gắn hai nhánh.
7. **Cần GPU:** DTDGC nested seed 7 đang xếp hàng. Từ 02/01: DTDGC seed 11 và 23 trên Helsinki, phần còn lại của DeepConvNet, một baseline đồ thị mới.
8. **Xác nhận trên bộ chưa xem.** CHB-MIT, Helsinki và Siena đều đã được nhìn. TUSZ là ứng viên, phải đăng ký để tải.
9. **Viết phần phương pháp và chọn tạp chí.** Bản thảo hiện vẫn theo hướng đánh giá lại. Phải trích các công trình đã dùng nền người bệnh và nhịp lặp trước đó.
