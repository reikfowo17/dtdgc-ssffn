# Khối nền bệnh nhân trên Helsinki

28/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/channel_mixing_study.py`, `block_study.py`, `stream_cache.py`.

## 1. Câu hỏi

Trên CHB-MIT, khối "độ lệch so với nền của chính bệnh nhân" giúp cả mạng phổ lẫn EEGNet. Nhưng CHB-MIT đã bị nhìn hơn 33 lần. Hỏi: lợi ích này có lặp lại trên bộ dữ liệu thứ hai, **không chỉnh gì thêm**, hay không?

Điều có thể làm khối này hỏng ở Helsinki, ghi trước: bản ghi ngắn (khoảng 1 giờ), trẻ sơ sinh có nhiều cơn, nên nền trượt 900 giây dễ lẫn cơn. Nhịp não trẻ sơ sinh cũng chậm hơn, trong khi 10 dải tần được chọn cho CHB-MIT.

## 2. Các bản

| Bản | Đầu vào | Khối nền |
|---|---|---|
| `plain` | Phổ 10 dải, 18 kênh | Không |
| `flat` | Như trên | Có |
| `eegnet` | EEG thô | Không |
| `eegnet_ref` | EEG thô | Có |

Giữ nguyên mọi tham số của CHB-MIT: nền 900 giây, 30 epoch, lật trái-phải cho `plain` và `flat`, seed 7, 11, 23, tối đa 128 giây mỗi lớp mỗi trẻ để train.

## 3. Cách chấm và quy tắc

- 79 trẻ, nhãn cơn khi ít nhất 2/3 chuyên gia đồng ý. Đoạn test trùng từng giây với benchmark chính. Chia 10 nhóm trẻ, train trên 9 nhóm. Benchmark chính bỏ từng trẻ, nên hai bên không so trực tiếp từng điểm một được.
- Số chính **S** như ở CHB-MIT (độ nhạy trung bình theo trẻ ở 0,5, 1 và 2 báo giả/giờ, sau W-EWMA), trên 46 trẻ có cơn. Số phụ: AUROC 10 giây.
- Hai phép so chính: `flat` − `plain` và `eegnet_ref` − `eegnet`.
- **Lặp lại được** khi cả hai phép so có S tăng ở ít nhất 2/3 seed và khoảng 95% theo trẻ của ít nhất một phép so không chứa 0.
- **Không lặp lại** khi S trung bình của hai phép so không dương. Các trường hợp còn lại ghi là **chưa rõ**.
- Chạy một lần. Không chỉnh độ dài nền, dải tần hay ngưỡng trên Helsinki rồi báo lại như kết quả chính.

## 4. Chẩn đoán thêm (viết 02:26, sau khi thấy số của `plain` và `flat`, trước khi có số của phần này)

Khối nền làm S của mạng phổ **giảm** trên Helsinki. Đây là phần tìm nguyên nhân, không phải kết quả chính. Chạy các cách tính nền của [vòng làm sạch nền](thu-nghiem-lam-sach-nen-2026-12-28.md) trên Helsinki, 10 nhóm trẻ, 3 seed.

- Nếu `oracle` (bỏ cơn thật khỏi nền) hơn `mean` rõ và gần bằng hoặc hơn `plain`: lỗi do **cơn lẫn vào nền**.
- Nếu `oracle` vẫn kém `plain`: lỗi không chỉ do cơn lẫn vào nền; nền trong bản ghi ngắn hoặc cách mạng dùng nền cũng có vấn đề.
- `gate` chỉ là ứng viên. Có hơn `mean` ở đây cũng chưa được coi là xác nhận, vì được thử sau khi đã nhìn Helsinki.

## 5. Kết quả chính

46 trẻ có cơn, 3 seed. Số: `results/spectral/helsinki_background/`.

| Bản | S seed 7 | S seed 11 | S seed 23 | S trung bình | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `plain` (phổ, không nền) | 44,1 | 42,5 | 42,9 | **43,2** | 0,83 | **71,3** |
| `flat` (phổ, có nền) | 33,5 | 35,7 | 36,0 | 35,1 | 0,95 | 68,9 |
| `eegnet` (không nền) | 22,2 | 29,1 | 28,5 | 26,6 | 0,95 | 63,9 |
| `eegnet_ref` (có nền) | 31,0 | 33,5 | 38,6 | 34,3 | 0,96 | 69,2 |

| Phép so | Chênh S theo seed | Chênh S (95%) | Trẻ tăng / giảm | Chênh AUROC (95%) |
|---|---|---|---:|---|
| `flat` − `plain` | −10,6; −6,8; −6,9 | −8,1 (−13,9 đến −2,3) | 9 / 24 | −2,3 (−6,6 đến 1,9) |
| `eegnet_ref` − `eegnet` | 8,8; 4,3; 10,1 | +7,7 (−3,4 đến 18,9) | 23 / 14 | +5,3 (−0,9 đến 11,4) |

**Theo quy tắc mục 3: không lặp lại.** S trung bình của hai phép so là −0,2, và chỉ một trong hai phép so tăng.

- Khối nền làm mạng phổ kém đi ở cả 3 seed, và có xu hướng giúp EEGNet nhưng chưa chắc.
- Cả hai mạng có nền đều dừng quanh S 34–35. Nền kéo EEGNet lên và kéo mạng phổ xuống cùng một mức.
- Vì vậy không được viết "khối nền giúp phát hiện cơn ở người mới" như kết luận chung. Chỉ được viết: có ích trên CHB-MIT, không lặp lại trên Helsinki.

## 6. Quan sát phụ, không định trước: mạng phổ không nền trên Helsinki

| So với `plain` | S của mạng kia | `plain` hơn (95%) | Trẻ tăng / giảm |
|---|---:|---|---:|
| `eegnet` cùng điều kiện | 26,6 | +16,6 (6,9 đến 26,3) | 28 / 9 |
| EEGNet của benchmark | 31,0 | +12,2 (2,2 đến 22,1) | 24 / 10 |
| TCN của benchmark | 35,2 | +8,0 (0,3 đến 15,7) | 23 / 11 |
| DTDGC-Lite của benchmark | 31,2 | +12,0 (6,8 đến 17,1) | |

Phải đọc dè dặt:

- `plain` là bản **đối chứng**, không phải bản được chọn trước để thắng. So nhiều cặp sau khi thấy số nên khoảng tin cậy lạc quan.
- EEGNet cùng điều kiện (26,6) yếu hơn EEGNet của benchmark (31,0), nên phải lấy bản benchmark làm mốc.
- Trên CHB-MIT, bản không nền này (`spec`, S 72,4) chỉ ngang EEGNet (72,6). Lợi thế chỉ thấy ở một bộ dữ liệu.
- Muốn khẳng định cần một bộ dữ liệu thứ ba chưa từng nhìn.

## 7. Kết quả chẩn đoán

Theo kế hoạch ở mục 4. `mean` trùng tuyệt đối với `flat`. Số: `results/spectral/background_clean/helsinki/`.

| Bản | S | Chênh so với `mean` (95%) | AUROC 10 giây |
|---|---:|---|---:|
| `plain` (không nền) | **43,2** | +8,1 (2,3 đến 13,9) | 71,3 |
| `mean` | 35,1 | | 68,9 |
| `start` | 36,2 | +1,1 (−4,5 đến 6,7) | 70,5 |
| `clip` | 35,7 | +0,6 (−0,5 đến 1,8) | 69,3 |
| `gate` | 35,2 | +0,1 (−2,1 đến 2,3) | 69,6 |
| `oracle` (bỏ cơn thật) | 33,2 | −1,9 (−6,3 đến 2,5) | **72,5** |
| `zscale` | 40,8 | +5,7 (1,6 đến 9,8) | 71,3 |
| `two` | 32,7 | −2,3 (−7,1 đến 2,4) | 68,9 |

- **Cơn lẫn vào nền không phải nguyên nhân.** Nền sạch lý tưởng tăng AUROC 3,6 điểm (0,6 đến 6,6) nhưng không tăng S, và S vẫn kém `plain`.
- **Cũng không phải do nền chưa ổn định lúc đầu.** Trong 1% giây nền có điểm cao nhất, phần thuộc 300 giây đầu là 5–6%, đúng bằng tỉ lệ thời gian (6,5%).
- `zscale` hơn `mean` trên Helsinki nhưng kém về AUROC trên CHB-MIT, và vẫn không hơn `plain`. Không nhận.
- **Nguyên nhân thật chưa tìm ra.** Điều chắc chắn chỉ là: thêm độ lệch so với nền làm mạng phổ kém đi trên bộ này, với mọi cách tính nền đã thử.
