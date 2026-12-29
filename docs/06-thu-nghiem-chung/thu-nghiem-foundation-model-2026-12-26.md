# Foundation model và kế hoạch thử (26/12/2026)

Phần 1 là kết quả đọc. Phần 2 ghi quy tắc thử **trước khi có số**. Kết quả sẽ thêm vào phần 3.

## 1. Đọc được gì

### 1.1 Foundation model có thắng mạng nhỏ trên CHB-MIT không?

| Nguồn | Cách đo | Kết quả trên CHB-MIT |
|---|---|---|
| [EEG-FM-Compass, 12/2026](https://arxiv.org/html/2612.20103) | Bỏ từng người ra, 23 ca, cửa sổ 4 giây, độ chính xác cân bằng, train toàn bộ | **ShallowConv 80,2**, Deformer 79,8, Conformer 78,6, OmniEEG 78,4, LUNA 78,1, EEGNet 77,4, CBraMod 74,2, REVE 73,7, UBM 72,4 |
| [CHORD, 12/2026](https://arxiv.org/html/2612.26484) | Test trên ít người, cửa sổ 10 giây, AUROC | CHORD-Large 0,879; REVE-Large 0,785; EEGNet 0,678 |
| [Bài kiểm tra đối chứng, 2026](https://arxiv.org/html/2607.24519) | Người mới, cửa sổ 4 giây, đóng băng mạng, AUROC | REVE 0,793; LaBraM 0,792; CBraMod 0,777; cùng mạng REVE nhưng trọng số ngẫu nhiên 0,701; đặc trưng thủ công 0,739 |
| [BioLT, 2026](https://arxiv.org/html/2612.19056) | Cửa sổ 10 giây, AUROC | Từng cửa sổ: đặc trưng thủ công 75,9; CBraMod 69,9; LaBraM 70,8. **Thêm ngữ cảnh dài:** 82,0; 80,0; 82,7 |

Điều rút ra:

- Các bảng không thống nhất. Bảng bỏ từng người ra là gần cách chia của ta nhất, và ở đó mạng nhỏ thắng phần lớn foundation model.
- Trong BioLT, thêm ngữ cảnh dài đem lại nhiều hơn việc đổi từ đặc trưng thủ công sang foundation model.
- [Kiểm tra bộ chia hay dùng](https://arxiv.org/html/2611.26929): ít nhất 13 bài khác dùng cùng cách chia chỉ test trên chb23 và chb24. Số AUROC 0,89 trong các bài đó không so được với ta.
- [Universal Brain Model, 12/2026](https://arxiv.org/html/2612.34411): ở 1 báo giả/giờ, bắt 75% cơn mỗi người so với 60% của SeizureTransformer. Train trên một bộ EEG da đầu công khai lớn, không phải CHB-MIT. Đây là bằng chứng mạnh nhất rằng tiền huấn luyện giúp **phát hiện cơn liên tục**.

### 1.2 Tiền huấn luyện học được gì?

- [Promises & Perils, 11/2026](https://arxiv.org/html/2611.37346): lợi rõ ở giấc ngủ và lâm sàng, nhưng gần như mất khi bộ phân loại có thêm phổ và hiệp phương sai.
- [Subject identity, 12/2026](https://arxiv.org/html/2612.32939): mạng nhớ danh tính người nhiều hơn nội dung. Với bài toán người mới, đây là rủi ro.
- [Low-frequency bias, 2026](https://arxiv.org/html/2608.01898): mạng nghiêng về tần số thấp do dạng phổ của EEG.
- [Controlled evaluation, 10/2026](https://arxiv.org/html/2610.32067): cần ba đối chứng là trọng số ngẫu nhiên, đặc trưng phổ, và chọn tầng không nhìn điểm test.
- Bài kiểm tra đối chứng ở trên từng phải đính chính vì đưa sai thang biên độ vào mạng. Phải kiểm tra đơn vị trước khi kết luận.

### 1.3 Về cách chia

[Thang giao thức đánh giá, 2026](https://arxiv.org/abs/2606.08226) chạy cùng một mạng qua bốn cách chia trên CHB-MIT cho bài toán **dự báo** cơn. AUROC trung vị giảm từ 0,973 xuống 0,606. Bài này rất gần ý "cách chia quyết định kết quả" của ta. Phải trích dẫn và nói rõ ta khác ở chỗ: phát hiện thay vì dự báo, tái lập một bài cụ thể, có tinh chỉnh theo bệnh nhân.

## 2. Quy tắc thử, chốt trước

Cả hai phép thử dùng CHB-MIT, trục CP, bỏ từng người ra (chb01 và chb21 là một người). Ngưỡng của mỗi người lấy từ những người khác. Số chính là độ nhạy trung bình theo người ở 1 báo giả/giờ, lưới ngưỡng mịn. Đây là thử thăm dò trên bộ đã nhìn nhiều lần, không phải xác nhận.

### Thử A: điểm số đã lưu, 5 mạng, 3 seed

Mã: `scripts/score_context/score_context_study.py`.

| Bản | Là gì |
|---|---|
| `raw` | Điểm gốc |
| `ewma` | W-EWMA theo khối, như trong bài |
| `saron` | W-EWMA thêm cổng của GVHD: k1 = 3, k2 = 6, β = 0,1. Đóng quá 300 giây thì mở lại |
| `hard` | Cổng cứng: dừng cập nhật khi z > 3, cùng cơ chế mở lại |
| `oracle` | Biết trước chỗ có cơn (±30 giây) và loại khỏi nền. Chỉ là mức trần, không dùng được thật |
| `tcn1` | Lớp học thêm, không nhìn quá khứ. Đối chứng cho hai bản dưới |
| `tcn63` | Như trên, nhìn lại 63 giây |
| `tcn511` | Như trên, nhìn lại 511 giây |

- **Giữ cổng** nếu `oracle` hơn `ewma` ít nhất 3 điểm khi lấy trung bình 5 mạng, và hơn ở ít nhất 4 mạng.
- **Giữ ngữ cảnh dài** nếu `tcn63` hoặc `tcn511` hơn cả `ewma` lẫn `tcn1` ít nhất 3 điểm, và hơn ở ít nhất 4 mạng.
- Các bản `tcn` dùng toàn bộ nhãn của người khác, nhiều hơn benchmark chính.
- Chưa nested hoàn toàn: điểm của người khác đến từ mạng đã học cả người đang test. Lỗi này có sẵn ở bước chọn ngưỡng.

### Thử B: đặc trưng đóng băng

Mã: `scripts/score_context/frozen_features_study.py`. Bộ phân loại là hồi quy logistic, dùng đúng số nhãn của benchmark: tối đa 128 giây mỗi lớp mỗi ca nguồn.

| Bản | Là gì |
|---|---|
| `fm` | CBraMod đã huấn luyện trên TUEG, không chứa CHB-MIT. Cửa sổ 10 giây quá khứ |
| `fm_rand` | Cùng mạng, trọng số ngẫu nhiên |
| `bp1`, `bp10` | Năng lượng dải tần, 1 giây và trung bình 10 giây |
| `bp10_ref` | `bp10` cộng log tỉ số với nền của chính bệnh nhân (nền nhân quả, 900 giây) |

- **Theo hướng foundation model** nếu `fm` hơn cả `fm_rand` và `bp10` ít nhất 3 điểm AUROC, và độ nhạy không kém EEGNet.
- **Giữ lớp tham chiếu nền** nếu `bp10_ref` hơn `bp10` ít nhất 3 điểm độ nhạy sau khi cả hai cùng qua W-EWMA.
- **Cửa sổ dài có lợi** nếu `bp10` hơn `bp1` ít nhất 3 điểm AUROC.

## 3. Kết quả

### Thử A (27/12/2026): cả hai ý đều không đạt quy tắc

Số thô: `results/comparison/pilots/score_context/` (5 mạng × 3 seed). Độ nhạy CP ở 1 FA/h, trung bình theo người, 3 seed:

| Mạng | `raw` | `ewma` | `saron` | `hard` | `oracle` | `tcn1` | `tcn63` | `tcn511` |
|---|---|---|---|---|---|---|---|---|
| DTDGC | 48,4 | 72,0 | 69,6 | 69,7 | 72,0 | 62,3 | 72,0 | 71,6 |
| DTDGC-Lite | 43,7 | 59,8 | 52,1 | 50,9 | 62,1 | 63,0 | 67,5 | 67,1 |
| EEGNet | 47,8 | 71,9 | 67,7 | 67,6 | 72,0 | 69,6 | 71,5 | 71,6 |
| DeepConvNet | 53,0 | 74,3 | 71,5 | 69,8 | 74,5 | 70,2 | 73,3 | 75,8 |
| TCN | 42,4 | 73,7 | 74,0 | 73,6 | 73,8 | 71,7 | 74,1 | 72,1 |

FA/h thật của các bản đã chuẩn hóa nằm trong 0,88–1,24; của `raw` là 1,16–1,38.

| So sánh | Chênh trung bình | Số mạng hơn | Theo người [95% CI], p Wilcoxon | Cần |
|---|---|---|---|---|
| `oracle` − `ewma` | +0,5 | 4/5 | [−0,8; +1,9], p = 0,155 | ≥ 3 và ≥ 4/5 |
| `saron` − `ewma` | −3,3 | 1/5 | [−5,1; −1,6], p = 0,001 | |
| `hard` − `ewma` | −4,0 | 0/5 | [−5,9; −2,1], p = 0,001 | |
| `tcn63` − `ewma` | +1,4 | 2/5 | [−0,8; +3,5], p = 0,256 | ≥ 3 và ≥ 4/5 |
| `tcn511` − `ewma` | +1,3 | 2/5 | [−1,3; +4,0], p = 0,098 | ≥ 3 và ≥ 4/5 |
| `tcn63` − `tcn1` | +4,3 | 5/5 | [+1,7; +6,9], p = 0,002 | ≥ 3 và ≥ 4/5 |

- **Bỏ cổng.** Kể cả khi biết trước chỗ có cơn, loại cơn khỏi nền chỉ thêm 0,5 điểm. Cơn lọt vào nền không phải nguyên nhân chính làm sót cơn ở CP.
- Cổng của GVHD với bộ số k1 = 3, k2 = 6, β = 0,1 làm giảm độ nhạy. Bộ số này do ta tự đặt và chỉ thử một bộ, nên kết quả không nói được cho mọi bộ số. Mức trần 0,5 điểm cho thấy chỉnh thêm khó có lợi.
- **Bỏ ngữ cảnh dài ở tầng điểm số.** Lớp học thêm hơn `tcn1` nhưng không hơn `ewma`. Riêng Lite tăng 7,7 điểm (`tcn63`), vẫn thấp hơn `ewma` của bốn mạng kia và cần toàn bộ nhãn của người khác.
- Thử A chỉ làm trên điểm số một chiều. Nó không trả lời được ngữ cảnh dài bên trong mạng (trên đặc trưng) có ích hay không.

**Kiểm tra thêm, làm sau khi đã thấy số:**

- AUROC của `tcn63` hơn `ewma` 5,6 điểm [4,2; 6,9], nhưng gần hết là do làm mượt. Trung bình trượt 10 giây trên `ewma` đã cho 86,4 / 86,4 / 88,8 / 87,5 / 88,2 (thứ tự mạng như bảng trên), còn `tcn63` là 86,7 / 87,5 / 89,0 / 88,9 / 88,4. Phần hơn còn lại là 0,6 điểm [−0,1; +1,4]. Không dùng mức 5,6 để nói ngữ cảnh dài có ích.
- Độ nhạy ở đây cao hơn bảng trong bài vì bài gộp tất cả cơn, còn ở đây lấy trung bình theo người. Khi gộp, `ewma` ra 50,4 / 41,0 / 47,3 / 52,3 / 48,3, sát với bài (48,1 / 41,8 / 46,7 / 52,7 / 50,0); phần lệch còn lại có thể do lưới ngưỡng khác nhau (chưa tách riêng).
- Hai cách tính cho kết luận khác hẳn về mức tuyệt đối (khoảng 50% so với 70%), nên bài phải ghi rõ đang dùng cách nào.

### Thử B

Xong lúc 04:30 ngày 27/12/2026. Số thô: `results/comparison/pilots/frozen_features/` (3 seed). Trung bình theo người, sau W-EWMA:

| Bản | AUROC | Độ nhạy ở 0,5 FA/h | ở 1 | ở 2 |
|---|---|---|---|---|
| `bp1` | 83,1 | 55,8 | 67,4 | 72,3 |
| `bp10` | 82,1 | 45,4 | 58,1 | 64,8 |
| `bp10_ref` | **84,6** | **64,5** | **68,6** | 73,7 |
| `fm_rand` | 82,3 | 55,1 | 66,0 | 73,1 |
| `fm` | 82,9 | 52,0 | 63,3 | **73,9** |

| Quy tắc | Số | Kết luận |
|---|---|---|
| `fm` hơn `fm_rand` ít nhất 3 điểm AUROC | +2,0 (−0,7 đến 4,7) | Không đạt |
| `fm` hơn `bp10` ít nhất 3 điểm AUROC | +4,4 (−0,1 đến 8,9) | Đạt mức điểm, khoảng tin cậy chạm 0 |
| `fm` không kém EEGNet về độ nhạy ở 1 FA/h | −8,6 (−17,3 đến 0,2) | Không đạt |
| `bp10_ref` hơn `bp10` ít nhất 3 điểm độ nhạy | +10,5 (0,7 đến 20,3) | **Đạt** |
| `bp10` hơn `bp1` ít nhất 3 điểm AUROC | −1,7 (−5,1 đến 1,7) | Không đạt |

AUROC trong bảng quy tắc là trên điểm số chưa chuẩn hóa; độ nhạy là sau W-EWMA.

- **Không theo hướng foundation model.** Kết luận chỉ cho CBraMod đóng băng, cửa sổ 10 giây và hồi quy logistic. Chưa thử tinh chỉnh cả mạng.
- **Giữ lớp tham chiếu nền.** Lưu ý: phần lớn mức tăng là bù lại chỗ `bp10` kém đi. So với `bp1` sau W-EWMA, `bp10_ref` chỉ hơn 1,3 điểm (−8,3 đến 10,8).
- Lớp nền làm được phần lớn việc của W-EWMA: khi **chưa** chuẩn hóa, `bp10_ref` hơn `bp1` 25,0 điểm độ nhạy (11,4 đến 38,6).
- Không bản nào hơn EEGNet.
