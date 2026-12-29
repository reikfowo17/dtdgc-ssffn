# Kiểm tra trên bộ dữ liệu thứ ba: Siena

28/12/2026. Mục 1 đến 4 viết **trước khi có số nào trên Siena**. Mã: `scripts/spectral/siena_study.py`.

## 1. Câu hỏi

1. Trên Helsinki, mạng phổ **không nền** (`plain`) hơn EEGNet của benchmark 12,2 điểm S, nhưng đây là quan sát sau khi thấy số. Có lặp lại trên bộ chưa từng nhìn không?
2. Khối nền giúp trên CHB-MIT, không lặp lại trên Helsinki. Trên bộ thứ ba thì thế nào?

## 2. Dữ liệu

[Siena Scalp EEG 1.0.0](https://physionet.org/content/siena-scalp-eeg/1.0.0/), giấy phép CC BY 4.0, đọc từ một bản sao trên Kaggle. 14 người lớn, 41 bản ghi, 47 cơn, khoảng 141 giờ, 512 Hz. Tạo 18 kênh lưỡng cực như CHB-MIT, hạ về 256 Hz, lọc 0,5–50 Hz như benchmark.

Nhãn lấy từ tệp `Seizures-list`. Giờ bắt đầu lấy theo **đầu tệp EDF**. Các chỗ phải quyết định, chốt trước:

| Tệp | Vấn đề | Cách xử lý |
|---|---|---|
| PN00-3 | Giờ kết thúc ghi 19.29.29, dài hơn một giờ và quá cuối tệp | Dùng 18.29.29 |
| PN05-3 | Danh sách ghi 06.01.23, đầu tệp ghi 06.01.13 | Dùng đầu tệp |
| PN14-3 | Danh sách ghi 16.17.45, đầu tệp ghi 19.17.45; giờ kết thúc và độ dài khớp với đầu tệp | Dùng đầu tệp |
| PN10-2 | Ghi hai giờ kết thúc | Dùng 11.41.04 |
| PN10-3 | Ghi cả lúc bắt đầu lâm sàng và điện não | Dùng lúc bắt đầu trên điện não, 15.43.59 |

## 3. Các bản

| Bản | Mô tả |
|---|---|
| `plain`, `flat` | Mạng phổ không nền và có nền, như Helsinki |
| `eegnet`, `eegnet_ref` | EEGNet 128 Hz không nền và có nền, như Helsinki |
| `bench_eegnet`, `bench_tcn` | Mạng của benchmark chính, cùng mã, 15 epoch, cửa sổ 1 giây 256 Hz |

Bỏ từng người (14 lượt), seed 7, 11, 23. Mỗi người train góp tối đa 128 giây mỗi lớp, lấy từ đầu tệp đầu tiên có cơn đến hết cơn đầu, như benchmark. Người test được chấm trên **toàn bộ** bản ghi của họ, vì không giây nào của họ dùng để train. Không chỉnh tham số nào.

## 4. Quy tắc

Số chính là S, chấm như Helsinki: ngưỡng lấy từ 13 người còn lại.

- **Phép so chính:** `plain` − `bench_eegnet`.
  - **Lặp lại được:** S tăng ở cả 3 seed và khoảng 95% theo người không chứa 0.
  - **Cùng chiều, chưa chắc:** S trung bình tăng và tăng ở ít nhất 2/3 seed, nhưng khoảng chứa 0.
  - **Không lặp lại:** các trường hợp còn lại.
- **Phép so phụ:** `flat` − `plain` và `eegnet_ref` − `eegnet`, đọc theo cùng ba mức.
- Chỉ có 14 người nên khoảng tin cậy sẽ rộng. Không thấy khác biệt không có nghĩa là hai mạng ngang nhau.
- Chạy một lần. Lỗi mã được sửa và ghi lại; không đổi dải tần, độ dài nền hay số epoch sau khi thấy số.

## 5. Phép thử thêm: train trên CHB-MIT, test thẳng trên Siena

Viết 04:05, trước khi có số nào trên Siena. Mã: `scripts/spectral/transfer_study.py`. Đây là kiểu đánh giá thứ ba mà [SzCORE](https://arxiv.org/pdf/2402.13005v2) đề nghị: người mới **và** bộ dữ liệu mới.

- **Train:** đoạn đầu của 23 người CHB-MIT, tối đa 128 giây mỗi lớp mỗi ca, như benchmark. Không dùng giây nào của Siena để train.
- **Test:** toàn bộ 14 người Siena. Ngưỡng vẫn lấy từ 13 người Siena còn lại, nên phép thử đo khả năng xếp hạng khi đổi bộ dữ liệu, không đo việc mang ngưỡng sang.
- **Các bản:** `plain`, `flat`, `eegnet`, `eegnet_ref`; seed 7, 11, 23; không chỉnh gì.
- **Câu hỏi:** khối nền có giúp khi **đổi bộ dữ liệu** không, vì biên độ và thiết bị khác nhau là lý do chính để có khối này. Phép so: `flat` − `plain` và `eegnet_ref` − `eegnet`, đọc theo ba mức ở mục 4.
- Kết quả phụ, không thay cho phép so chính ở mục 4.

## 6. Kiểm tra dữ liệu, trước khi có điểm

- 41 tệp, 47 cơn; nhãn từng giây của lượt tiền xử lý trùng tuyệt đối với nhãn dùng để chấm ở cả 14 người.
- Biên độ lệch nhiều giữa các tệp: độ lệch chuẩn từ 10 đến 220 µV. Các tệp trên 130 µV gồm PN03-1, PN05-3, PN05-4, PN07-1, PN11-1, PN13-2, có thể do nhiễu điện cực. Giữ nguyên, không loại tệp nào.

## 7. Kết quả: train CHB-MIT, test Siena

14 người, 3 seed. Số: `results/spectral/siena/chb_to_siena/`.

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|
| `plain` | 45,5 | 41,7 | 1,04 | 74,1 |
| `flat` (có nền) | 58,4 | 60,5 | 0,93 | **89,3** |
| `eegnet` | 58,7 | 59,0 | 1,06 | 79,6 |
| `eegnet_ref` (có nền) | **62,5** | **63,1** | 0,90 | 84,5 |

| Phép so | Chênh S theo seed | Chênh S (95%) | Chênh AUROC (95%) | Mức theo mục 4 |
|---|---|---|---|---|
| `flat` − `plain` | 12,1; 10,3; 16,3 | +12,9 (−1,6 đến 27,4) | +15,2 (1,6 đến 28,8) | Cùng chiều, chưa chắc |
| `eegnet_ref` − `eegnet` | −2,1; 4,4; 9,3 | +3,9 (−15,9 đến 23,6) | +4,9 (−0,2 đến 10,1) | Cùng chiều, chưa chắc |

- Khi đổi bộ dữ liệu, khối nền có xu hướng giúp, rõ nhất ở AUROC của mạng phổ. Điều này hợp với lý do đặt khối: bỏ khác biệt biên độ giữa máy và người.
- Mạng phổ không nền **kém** EEGNet 13,2 điểm S (−29,2 đến 2,9) khi đổi bộ dữ liệu. Lợi thế của nó trên Helsinki không mang sang được tình huống này.

## 8. Kết quả trong Siena: cặp EEGNet

14 người, bỏ từng người, 3 seed. Số: `results/spectral/siena/within/`.

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|
| `eegnet` | 63,4 | 68,5 | 1,03 | **89,7** |
| `eegnet_ref` (có nền) | **66,8** | **72,3** | 0,90 | 86,3 |

`eegnet_ref` − `eegnet`: S theo seed 10,3; −4,0; 3,9; trung bình +3,4 (−10,9 đến 17,7), 8 người tăng, 4 người giảm. Mức: **cùng chiều, chưa chắc**. AUROC lại giảm ở cả 3 seed (−3,4; −11,3 đến 4,5), nên không coi đây là bằng chứng khối nền có ích.

Phép so chính (`plain` − `bench_eegnet`) và cặp `flat` − `plain` chưa có điểm lúc 06:40.

## 9. Kết quả trong Siena: phép so chính (có điểm lúc 07:15)

14 người, bỏ từng người, 3 seed. Số: `results/spectral/siena/within/`.

| Bản | S | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|
| `plain` (phổ, không nền) | **73,9** | **75,4** | 0,77 | **91,0** |
| `flat` (phổ, có nền) | 71,7 | 73,9 | 0,98 | 89,9 |
| `eegnet` (128 Hz, 30 epoch) | 63,4 | 68,5 | 1,03 | 89,7 |
| `eegnet_ref` | 66,8 | 72,3 | 0,90 | 86,3 |
| `bench_eegnet` (như benchmark) | 53,2 | 54,6 | 1,00 | 82,6 |
| `bench_tcn` (như benchmark) | 60,1 | 62,5 | 0,90 | 84,4 |

| Phép so | Chênh S theo seed | Chênh S (95%) | Người tăng / giảm | Chênh AUROC (95%) | Mức |
|---|---|---|---:|---|---|
| `plain` − `bench_eegnet` (**chính**) | 16,9; 19,9; 25,4 | **+20,7 (5,6 đến 35,8)** | 9 / 1 | +8,4 (−1,0 đến 17,8) | **Lặp lại được** |
| `flat` − `plain` (phụ) | 1,3; −2,3; −5,6 | −2,2 (−5,7 đến 1,3) | 2 / 4 | −1,1 (−4,0 đến 1,8) | Không lặp lại |

### Kiểm tra sau khi thấy số

- Bỏ lần lượt từng người, chênh lệch chính vẫn từ 16,6 đến 23,2 và khoảng 95% vẫn không chứa 0 ở cả 14 lần. Trung vị theo người là +11,7.
- **Cách train khác nhau.** `bench_eegnet` dùng cấu hình của benchmark (cửa sổ 1 giây, 256 Hz), còn `plain` dùng cấu hình của vòng thử khối (30 epoch, lật trái-phải, nhìn khoảng 2,5 giây). So với `eegnet` train theo cấu hình của vòng thử khối, chênh còn +10,5 (−6,4 đến 27,5), **chưa chắc**. Một phần lợi thế có thể đến từ cách train và cửa sổ.
- So với `bench_tcn`: +13,8 (0,1 đến 27,5), sát 0.

### Đọc chung ba bộ dữ liệu: `plain` so với EEGNet của benchmark

| Tình huống | Chênh S (95%) |
|---|---|
| CHB-MIT, 23 người | Ngang nhau (72,4 và 72,6) |
| Helsinki, 46 bé (thấy sau) | +12,2 (2,2 đến 22,1) |
| Siena, 14 người (quy tắc viết trước) | +20,7 (5,6 đến 35,8) |

Khi train CHB-MIT rồi test Siena, `plain` lại thấp hơn EEGNet cùng cách train 13,2 điểm (−29,2 đến 2,9).

**Được viết:** một mạng phổ 9.657 tham số hơn EEGNet của benchmark trên người mới ở Helsinki và Siena, và ngang ở CHB-MIT. **Chưa được viết:** kiến trúc phổ tốt hơn EEGNet nói chung. Muốn vậy phải train cả hai cùng một cách, và so với cả DeepConvNet, TCN, DTDGC trên cùng dữ liệu.

**Khối nền:** không giúp trên Siena, có hại trên Helsinki, có ích trên CHB-MIT. Không dùng làm đóng góp.
