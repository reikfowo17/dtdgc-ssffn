# Thử từng ý tưởng của paper gốc và ghép kiến trúc mới

> **Tóm tắt.** Trên người mới, so phổ với nền của chính bệnh nhân là phần có ích nhất; chọn bộ mã hóa thô nào gần như không đổi kết quả. Mạng chỉ có phổ và nền (10.017 tham số) đạt S 77,0 so với 72,6 của EEGNet khi bỏ từng người ra, nhưng khoảng tin cậy của chênh lệch chứa 0 và mức tăng dồn vào vài người. Chưa được viết là thắng EEGNet. Xem mục 9 và 10.

27/12/2026. Phần quy tắc viết **trước khi có số**. Mã: `scripts/spectral/stream_cache.py`, `scripts/spectral/block_study.py`, `scripts/spectral/block_report.py`.

## 1. Cách thử

- **Dữ liệu:** CHB-MIT, trục người mới (CP), EEG liên tục từ sau cơn đầu tiên, 24 ca, 23 người. Hạ từ 256 xuống 128 Hz (tín hiệu đã lọc 0,5–50 Hz).
- **Giây có nhãn để học:** giống benchmark chính, tối đa 128 giây nền và 128 giây cơn mỗi ca, lấy từ phần trước hết cơn đầu. Bản có ngữ cảnh chỉ được thêm EEG quá khứ, không thêm nhãn.
- **Chia:** 6 nhóm theo người, chb01 và chb21 cùng nhóm. Đây là chỗ khác benchmark chính (bỏ từng người ra), nên số không so trực tiếp với bảng trong bài. EEGNet và ShallowConvNet được chạy lại trong cùng điều kiện để làm mốc.
- **3 seed:** 7, 11, 23. Cùng 30 epoch, cùng bộ tối ưu cho mọi bản.
- Mọi khối chỉ nhìn quá khứ. Chấm liên tục cho điểm trùng với chấm từng cửa sổ (đã kiểm tra).
- Các khối "của paper" là bản dựng lại gọn trong cùng một khung, không phải mã DTDGC-SSFFN gốc. Kết quả nói về **ý tưởng**, không phải về mạng gốc.

## 2. Số đo và quy tắc chọn

- **S** (số chính): trung bình theo người của độ nhạy ở 0,5, 1 và 2 báo giả/giờ, sau W-EWMA, ngưỡng lấy từ những người khác. Gộp ba mức để bớt nhiễu.
- **AUROC 10 giây** (số phụ): AUROC sau W-EWMA và trung bình trượt 10 giây. Phải làm mượt trước, vì thử A cho thấy riêng làm mượt đã tăng AUROC khoảng 5 điểm.
- **Tách người để chọn và để xác nhận:** xếp người theo tên, người thứ 1, 3, 5… (12 người) là nhóm *dev*, 11 người còn lại là nhóm *xác nhận*. Chỉ chọn khối bằng nhóm dev.
- **Nhận một thay đổi** khi S dev tăng ít nhất 1,5 điểm, tăng ở ít nhất 2/3 seed, và AUROC 10 giây (dev và chung) không giảm quá 0,5 điểm. Không đạt thì giữ bản đơn giản hơn.
- **Kết luận thắng EEGNet** chỉ khi khoảng tin cậy 95% theo người của chênh S không chứa 0.
- CHB-MIT đã được nhìn nhiều lần. Toàn bộ là thăm dò, muốn đưa vào bài phải chạy lại đúng benchmark chính và một bộ dữ liệu khác.

## 3. Danh sách thử

**Vòng 1: từng ý tưởng của paper gốc** (đều nhìn 1 giây)

| Bản | Thay đổi |
|---|---|
| `eegnet`, `shallow` | Mốc |
| `paper` | Đủ ý tưởng: nhiều cỡ kernel, wavelet, đồ thị hai topology, cổng kênh, cross-attention |
| `p_nograph`, `p_nogate`, `p_cat`, `p_noraw`, `p_nocwt` | Bỏ lần lượt đồ thị, cổng, cross-attention (thay bằng nối), nhánh không gian, nhánh phổ |
| `p_bands` | Thay wavelet bằng 10 dải tần, cửa sổ 2 giây, lấy log |
| `core` | Nhiều cỡ kernel + 10 dải tần, nối thẳng, không đồ thị, không cổng |
| `core_single` | Như `core`, chỉ một cỡ kernel |
| `core_pool`, `core_edge` | Gộp kênh bằng trung bình và lớn nhất; hoặc bằng nhóm mềm học được (ý của HyBrain) |
| `core_ref` | Thêm tỉ số so với nền 15 phút của chính bệnh nhân |

**Vòng 2: ngữ cảnh**, đặt lên bản thắng vòng 1 và lên EEGNet: trung bình 10 giây, GRU 10 giây, tích chập giãn 15 và 31 giây, chú ý 30 giây, nhiều thang 5 và 30 giây.

**Vòng 2b: đối xứng trái-phải** (thêm lúc 02:15, trước khi có số nào): `mirror_both` (tên khi chạy: `_flip`) chạy cùng một bộ mã hóa trên bản gốc và bản lật trái-phải rồi lấy trung bình; `mirror_aug` (`_flipaug`) chỉ lật ngẫu nhiên khi huấn luyện. Đây là cách dùng hình học điện cực mà không cần đồ thị. Thử trên `core` và EEGNet.

**Vòng 3:** ghép các khối được nhận, so với EEGNet gắn cùng phần thêm.

**Vòng 3a** (thêm lúc 02:46, sau khi thấy số của `eegnet`, `core`, `core_ref`, `paper`): `eegnet_bands` và `eegnet_ref` gắn đúng nhánh dải tần và khối nền của `core_ref` vào EEGNet, để biết lợi ích đến từ phần thêm hay từ kiến trúc; `core_ref_flip` thêm đối xứng trái-phải; `core_ref_noraw` bỏ nhánh thô, chỉ giữ phổ.

**Vòng 3b** (thêm lúc 03:36, sau khi thấy 8 bản đầu của vòng 1): `core_cwt` thay dải tần bằng wavelet không lấy log trong `core`; `core_ref_graph` thêm đồ thị vào `core_ref`; `shallow_ref` gắn nhánh dải tần và khối nền vào ShallowConvNet. Lý do: bỏ đồ thị và đổi wavelet sang dải tần đều làm giảm S trong khung `paper`, nên phải thử lại trong khung gọn. Lúc 04:16, sau khi thấy `p_nocwt` đạt quy tắc, thêm `core_nospec`: bản gọn chỉ có nhánh thô. Lúc 04:53, sau khi thấy vòng 2b, thêm `core_ref_flipaug` (bản ghép đầy đủ) và `eegnet_ref_flipaug` (EEGNet gắn cùng phần thêm).

**Vòng 4** (thêm lúc 05:22, sau khi thấy vòng 3a, trong đó bản không có nhánh thô ngang bản có): `spec` chỉ có 10 dải tần; `spec_ref_flipaug` thêm nền bệnh nhân và lật khi huấn luyện; `spec_ref_mean10` chỉ làm mượt 10 giây (đối chứng); `spec_ref_gru10` và `spec_ref_tcn31` là ngữ cảnh có học. Ngữ cảnh có học chỉ được nhận nếu hơn cả bản không ngữ cảnh lẫn `spec_ref_mean10`. `core_ref_graph` và `core_cwt` chuyển từ vòng 3b sang cuối vòng này.

**Vòng 5: xác nhận** (thêm lúc 06:01, trước khi có số): chạy lại `eegnet`, `spec_ref_flipaug` và `eegnet_ref` với cách chia bỏ từng người ra (23 lượt), giống benchmark chính. Giữ nguyên mọi thiết lập khác. Coi là lặp lại được nếu S chung vẫn hơn EEGNet ở cả 3 seed. Đây vẫn là cùng 23 người, nên không phải xác nhận độc lập.

## 4. Kết quả vòng 1

Trung bình 3 seed, 23 người. "Báo giả/giờ" đo tại mức đặt 1. Số trong ngoặc là khoảng tin cậy 95% theo người.

| Bản | S dev | S xác nhận | S chung | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `eegnet` | 81,6 | 59,7 | 71,1 | 1,04 | 87,5 |
| `shallow` | 84,9 | 63,4 | 74,6 | 1,02 | 88,2 |
| `paper` | 84,5 | 59,2 | 72,4 | 0,96 | 83,7 |
| `p_nograph` | 83,9 | 55,6 | 70,3 | 0,99 | 82,9 |
| `p_nogate` | 84,3 | 55,8 | 70,7 | 1,00 | 84,1 |
| `p_cat` | 83,2 | 55,5 | 69,9 | 1,02 | 85,6 |
| `p_noraw` | 84,7 | 50,8 | 68,5 | 1,01 | 85,5 |
| `p_nocwt` | **87,8** | 59,3 | 74,2 | 1,04 | 87,5 |
| `p_bands` | 81,5 | 54,8 | 68,7 | 0,97 | 83,6 |
| `core` | 86,5 | 60,4 | 74,1 | 1,07 | 87,1 |
| `core_single` | 85,0 | 59,5 | 72,8 | 0,98 | 86,7 |
| `core_pool` | 86,0 | 60,3 | 73,7 | 0,98 | 85,6 |
| `core_edge` | 87,0 | 61,2 | 74,6 | 1,02 | 86,2 |
| `core_ref` | 86,9 | **64,4** | **76,2** | 1,02 | **90,3** |

**Từng ý của paper gốc**

| Ý | So sánh | Chênh S chung | Chênh AUROC | Quy tắc |
|---|---|---|---|---|
| Đồ thị | có so với bỏ | +2,1 (0,3 đến 3,8) | +0,9 (−1,1 đến 2,9) | Không đạt: S dev chỉ +0,6 |
| Cổng kênh | có so với bỏ | +1,7 (−1,4 đến 4,8) | −0,4 (−3,1 đến 2,3) | Không đạt |
| Cross-attention | có so với nối thẳng | +2,5 (−0,5 đến 5,5) | −1,9 (−4,6 đến 0,9) | Không đạt |
| Wavelet | có so với bỏ | −1,8 (−4,6 đến 1,0) | −3,8 (−7,7 đến 0,2) | **Bỏ đi thì đạt** |
| Nhánh không gian | có so với bỏ | +3,9 (−0,9 đến 8,8) | −1,8 (−4,8 đến 1,3) | Không đạt: S dev −0,2 |
| Nhiều cỡ kernel | `core` so với `core_single` | +1,3 (−0,1 đến 2,6) | +0,5 (−0,3 đến 1,3) | Đạt sát mức: S dev +1,6 |

**Đọc kết quả**

- Bỏ đồ thị làm S chung giảm và khoảng tin cậy không chứa 0, nhưng mức giảm gần như chỉ nằm ở nhóm xác nhận. Không nên viết "đồ thị vô ích"; nên viết là lợi ích nhỏ và không đạt quy tắc đã đặt.
- Không bản nào thắng EEGNet theo tiêu chuẩn đã chốt. Bản gần nhất là `core_ref`: S +5,0 (−0,6 đến 10,6), AUROC +2,9 (−0,3 đến 6,0).
- `core_ref` so với `core`: AUROC +3,2 (0,7 đến 5,7), S chung +2,1 (−1,5 đến 5,8), S dev +0,4. Theo quy tắc thì **chưa nhận** khối nền.
- Nhóm dev gần chạm trần: 8/12 người đạt từ 94 trở lên ở `core`. Quy tắc dựa trên S dev vì vậy ít nhạy. Đây là hạn chế của cách chọn, tôi không đổi quy tắc sau khi thấy số.
- Có 14 bản được so với nhau trên cùng 23 người và chưa hiệu chỉnh cho so sánh nhiều lần.

## 5. Kết quả vòng 2b: đối xứng trái-phải

| Bản | S dev | S xác nhận | S chung | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `core` | 86,5 | 60,4 | 74,1 | 1,07 | 87,1 |
| `core_flip` | **88,7** | 61,6 | 75,7 | 0,95 | 87,1 |
| `core_flipaug` | 88,1 | **63,1** | **76,1** | 0,98 | 87,1 |
| `eegnet` | 81,6 | 59,7 | 71,1 | 1,04 | 87,5 |
| `eegnet_flip` | 84,6 | 60,0 | 72,8 | 0,99 | 88,2 |
| `eegnet_flipaug` | 84,7 | 61,0 | 73,3 | 1,00 | 88,8 |

- Cả bốn so sánh đều **đạt quy tắc**. Chênh S chung: `core_flip` +1,7 (0,1 đến 3,2), `core_flipaug` +2,1 (0,2 đến 4,0), `eegnet_flip` +1,7 (−0,7 đến 4,1), `eegnet_flipaug` +2,2 (0,0 đến 4,4).
- Lật khi huấn luyện không thêm tham số và không thêm phép tính lúc chạy, nên chọn bản này.
- Mức lợi ở EEGNet và ở bản gọn như nhau. Đây là kỹ thuật huấn luyện chung, không phải ưu thế của kiến trúc, và Channel Reflection (2024) đã làm trước.

## 6. Kết quả vòng 3a: lợi ích đến từ đâu

| Bản | Tham số | S dev | S xác nhận | S chung | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `eegnet` | 3.505 | 81,6 | 59,7 | 71,1 | 1,04 | 87,5 |
| `eegnet_bands` | 13.097 | 87,2 | 60,8 | 74,6 | 0,99 | 87,0 |
| `eegnet_ref` | 13.457 | **87,7** | **65,8** | **77,2** | 1,00 | 89,6 |
| `core_ref` | 16.705 | 86,9 | 64,4 | 76,2 | 1,02 | 90,3 |
| `core_ref_flip` | 16.705 | 87,4 | 64,8 | 76,6 | 1,02 | **90,9** |
| `core_ref_noraw` | 10.017 | 87,2 | 64,4 | 76,3 | 0,99 | 90,1 |

- `eegnet_ref` hơn `eegnet` 6,1 điểm S (0,1 đến 12,0), p = 0,028. Đây là so sánh duy nhất với EEGNet có khoảng tin cậy không chứa 0, và chưa hiệu chỉnh cho nhiều so sánh.
- Khối nền đứng riêng tăng AUROC ở cả hai khung: +2,6 (0,7 đến 4,6) trên `eegnet_bands`, +3,2 (0,7 đến 5,7) trên `core`. Phần tăng S thì chưa chắc chắn: +2,6 (−1,6 đến 6,8) và +2,1 (−1,5 đến 5,8).
- Bỏ nhánh thô không làm kém đi: S +0,2 (−0,9 đến 1,3), AUROC −0,2 (−1,4 đến 0,9).
- Khi đã có khối nền, lật trái-phải chỉ thêm 0,4 điểm S (−0,5 đến 1,4), không đạt quy tắc.
- Nhánh thô của ta không hơn EEGNet: `eegnet_ref` − `core_ref` = +1,0 (−0,2 đến 2,3).

## 7. Kết quả vòng 3b: kiến trúc ghép và EEGNet gắn cùng phần thêm

| Bản | S dev | S xác nhận | S chung | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `eegnet` | 81,6 | 59,7 | 71,1 | 1,04 | 87,5 |
| `eegnet_ref_flipaug` | 87,4 | **65,9** | 77,1 | 0,98 | 89,7 |
| `core_ref_flipaug` (bản ghép) | **88,3** | 65,3 | **77,3** | 0,97 | **90,8** |
| `shallow_ref` | 87,2 | 65,4 | 76,8 | 0,96 | 89,4 |
| `core_nospec` | 84,0 | 61,1 | 73,1 | 1,01 | 87,2 |

- Bản ghép hơn EEGNet gốc 6,2 điểm S (0,4 đến 11,9), p = 0,033; AUROC +3,3 (−0,7 đến 7,3).
- **Nhưng bản ghép không hơn EEGNet gắn cùng phần thêm:** S +0,2 (−0,9 đến 1,3), AUROC +1,1 (−0,7 đến 2,8).
- Ba bộ mã hóa thô khác nhau (EEGNet, ShallowConvNet, nhiều cỡ kernel) cộng khối nền đều cho S khoảng 76–77.
- So với EEGNet cũng được lật khi huấn luyện, khối phổ và nền chỉ còn +3,8 (−1,9 đến 9,4), chưa chắc chắn.

**Kiểm tra độ bền (làm sau khi thấy số).** Trung vị chênh lệch theo người là **0**. Mức tăng dồn vào chb12 (khoảng +46 đến +50), chb24, chb15 và chb02. Bỏ riêng chb12:

| So với `eegnet` | Đủ 23 người | Bỏ chb12 |
|---|---|---|
| `eegnet_ref` | +6,1 (0,1 đến 12,0) | +4,0 (−0,4 đến 8,5) |
| `core_ref_flipaug` | +6,2 (0,4 đến 11,9) | +4,4 (−0,2 đến 9,0) |

Không được viết "thắng EEGNet" từ các số này. Cách nói đúng: khối nền có thể cứu vài bệnh nhân khó, cần xác nhận trên dữ liệu khác.

## 8. Kết quả vòng 4: chỉ phổ, và ngữ cảnh

| Bản | Tham số | S dev | S xác nhận | S chung | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `spec` (10 dải tần, không nền) | 9.657 | 83,7 | 60,2 | 72,4 | 0,96 | 85,9 |
| `core_ref_noraw` (phổ + nền) | 10.017 | 87,2 | 64,4 | 76,3 | 0,99 | **90,1** |
| `spec_ref_flipaug` (phổ + nền + lật) | 10.017 | **87,6** | **66,9** | **77,7** | 0,99 | **90,1** |
| `spec_ref_mean10` | 10.017 | 85,1 | 60,4 | 73,3 | 0,96 | 85,7 |
| `spec_ref_gru10` | 16.353 | 82,0 | 61,8 | 72,3 | 1,00 | 88,3 |

- **Khối nền là phần tạo ra khác biệt:** thêm nền vào `spec` tăng AUROC 4,1 điểm (1,6 đến 6,7) và S 3,9 điểm (−0,3 đến 8,0).
- **Không cần nhánh thô:** `core_ref_flipaug` − `spec_ref_flipaug` = −0,4 điểm S (−1,7 đến 0,9), AUROC +0,7 (−1,0 đến 2,4).
- **Ngữ cảnh 10 giây bên trong mạng làm kém đi:** GRU −4,0 điểm S (−7,8 đến −0,2); trung bình −3,0 (−7,6 đến 1,6). Có thể do nhãn quá ít (128 giây mỗi lớp mỗi ca) và W-EWMA đã làm phần việc theo thời gian; chưa kiểm chứng nguyên nhân.
- `spec_ref_flipaug` − `eegnet`: S +6,6 (0,3 đến 12,8), p = 0,028; AUROC +2,6 (−0,5 đến 5,7).

**Đồ thị, wavelet và ngữ cảnh 31 giây trong khung gọn**

| So sánh | Chênh S dev | Chênh S chung | Chênh AUROC |
|---|---:|---|---|
| `core_ref_graph` − `core_ref` (thêm đồ thị) | +0,3 | +0,4 (−0,9 đến 1,7) | +1,9 (−1,4 đến 5,2) |
| `core_cwt` − `core` (wavelet thay dải tần) | +1,1 | −0,3 (−2,4 đến 1,8) | +0,3 (−1,5 đến 2,0) |
| `spec_ref_tcn31` − `core_ref_noraw` | −1,3 | −2,2 (−7,7 đến 3,2) | −2,6 (−6,6 đến 1,5) |

- Đồ thị không còn mức lợi 2 điểm S như ở vòng 1. AUROC của `core_ref_graph` là 92,2, cao nhất trong mọi bản, nhưng khoảng tin cậy của mức tăng còn chứa 0.
- Wavelet không kém dải tần trong khung gọn. Kết quả vòng 1 (bỏ wavelet thì tốt hơn) vì vậy chỉ đúng trong khung `paper`; lý do giữ dải tần là đơn giản hơn, không phải chính xác hơn.
- Ngữ cảnh 31 giây có học không hơn bản không ngữ cảnh.

**Vòng 2 không có kết quả.** 12 bản ngữ cảnh đặt lên `core` và EEGNet chạy trên năm phiên CPU của Kaggle và bị cắt ở giới hạn 12 giờ, trưa 27/12. Nhật ký chỉ ghi `core_mean10` và `core_gru10` train xong hai seed, `core_tcn15` xong một seed. Script chỉ ghi điểm sau khi đủ ba seed nên không có điểm nào được lưu. Vì vậy kết luận về ngữ cảnh ở mục này chỉ áp dụng cho mạng chỉ dùng phổ; với mạng có nhánh thô thì chưa kiểm tra. Nếu chạy lại, cần dùng GPU và lưu điểm sau từng seed.

## 9. Kiến trúc đề xuất và mức độ mới

**Mạng phổ so với nền bệnh nhân** (`spec_ref_flipaug`, 10.017 tham số):

1. Đầu vào: 18 kênh lưỡng cực, 128 Hz. Mỗi giây tính phổ trên hai cửa sổ Hann 2 giây, lệch nhau 0,5 giây, chỉ nhìn quá khứ (khoảng 2,5 giây tín hiệu).
2. Năng lượng 10 dải từ 0,5 đến 45 Hz cho mỗi kênh, lấy log.
3. Nền của chính bệnh nhân: trung bình trượt nhân quả của log năng lượng, hằng số thời gian 900 giây, tính tới giây trước đó, không cần nhãn. Mạng nhận cả log năng lượng và phần chênh so với nền.
4. Một lớp tuyến tính dùng chung cho mọi kênh (16 chiều), nối 18 kênh lại, một lớp tuyến tính 32 chiều, rồi lớp phân loại.
5. Khi huấn luyện: lật ngẫu nhiên kênh trái-phải.
6. Đầu ra qua W-EWMA như benchmark chính.

**So với paper gốc:** giữ ý phổ nhiều dải tần theo từng kênh. Bỏ đồ thị, cổng kênh, cross-attention và nhánh thô vì chưa cho thấy lợi ích rõ trong khung gọn. Thêm nền bệnh nhân.

**Không phần nào là mới hoàn toàn**

| Phần | Đã có ở đâu |
|---|---|
| So với nền của bệnh nhân | Tỉ số biên độ của [Saab và Gotman](https://aesnet.org/abstractslisting/detection-of-epileptic-seizure-onset) (2005); hiệu chỉnh nền bằng trung vị cho [EEG hồi sức](https://sciencedirect.com/science/article/abs/pii/S0925231220309036) (2020, mới đọc tóm tắt) |
| Lật trái-phải | [Channel Reflection](https://arxiv.org/html/2412.03224) |
| Năng lượng dải tần | Chuẩn từ lâu |

**Điều có thể là đóng góp**, nếu xác nhận được trên dữ liệu khác:

- Bằng chứng có đối chứng rằng trên người mới, việc so với nền bệnh nhân quan trọng hơn việc chọn bộ mã hóa: bốn cách mã hóa khác nhau cho kết quả ngang nhau.
- Một khối nhỏ gắn được vào mạng có sẵn, không cần nhãn của người mới.

**Chưa được kết luận**

- Chưa thắng EEGNet gắn cùng khối. Mức hơn EEGNet gốc dồn vào vài người.
- Chưa thử trên Helsinki, PS và FT. Trẻ sơ sinh có phổ khác, nên không được suy ra.
- Chưa chạy mã DTDGC-SSFFN gốc trong vòng này; các khối là bản dựng lại gọn.
- 33 bản được thử trên cùng 23 người, chưa hiệu chỉnh cho so sánh nhiều lần.

**Bước tiếp theo nên làm:** chốt cấu hình này, không chỉnh thêm trên CHB-MIT, rồi chạy một lần trên Helsinki cùng EEGNet và EEGNet gắn khối nền, với quy tắc viết trước.

## 10. Vòng 5: chia bỏ từng người ra, giống benchmark chính

| Bản | S dev | S xác nhận | S chung | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `eegnet` | 83,2 | 61,0 | 72,6 | 73,4 | 1,01 | 88,1 |
| `spec_ref_flipaug` | 86,8 | 66,2 | 77,0 | 78,2 | 0,98 | **91,1** |
| `eegnet_ref` | 86,8 | **67,1** | **77,4** | **78,5** | 1,03 | 90,4 |

| So với `eegnet` | Chênh S theo seed | Chênh S chung | p Wilcoxon | Bỏ chb12 | Chênh AUROC |
|---|---|---|---:|---|---|
| `spec_ref_flipaug` | +5,3; +6,3; +1,6 | +4,4 (−2,0 đến 10,8) | 0,53 | +2,7 (−2,9 đến 8,3) | +3,1 (−2,2 đến 8,3) |
| `eegnet_ref` | +5,9; +6,6; +1,9 | +4,8 (−1,9 đến 11,5) | 0,37 | +3,0 (−2,8 đến 8,7) | +2,3 (−0,9 đến 5,6) |

- **Đạt** quy tắc lặp lại đã ghi trước (hơn ở cả 3 seed).
- **Không có ý nghĩa thống kê.** Khoảng tin cậy chứa 0 và trung vị theo người là 0. Khoảng tin cậy không chứa 0 ở vòng 3 và 4 **không giữ được** khi đổi cách chia, nên không dùng các số đó để kết luận.
- Mức tăng vẫn dồn vào chb24 (+53), chb12 (+43) và chb20 (+19). Một số người giảm, như chb18 (−11).

**Kết luận chung:** khối nền bệnh nhân là ứng viên tốt nhất, chưa phải kết quả đã chứng minh.

