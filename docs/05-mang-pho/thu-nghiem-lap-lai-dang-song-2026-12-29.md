# Độ lặp lại của dạng sóng theo thời gian

29/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/repetition_study.py` và `scripts/spectral/reference_detector.py`.

## 1. Vì sao thử

- Trên Helsinki, mạng phổ có AUC trung vị theo bé khoảng 0,77 (0,85 khi chỉ chấm các giây cả ba người đọc đồng ý). [SVM của Tapani và cộng sự](https://ar5iv.labs.arxiv.org/html/2202.12023), cũng trên 79 bé và cũng chia 10 nhóm, đạt 0,992. Dữ liệu có đủ thông tin mà mạng của ta chưa lấy được.
- Trong [bài năm 2019 cùng nhóm](https://doi.org/10.1142/S0129065718500302) (mới đọc tóm tắt), **một đặc trưng duy nhất** đo mức giống nhau giữa các gai liên tiếp đạt AUC trung vị 0,933.
- Cơn là một dạng sóng **lặp đi lặp lại**. Phổ công suất bỏ pha nên không phân biệt được sóng lặp đều với nhiễu cùng dải tần. DTDGC, Lite, EEGNet và mạng phổ đều không có khối so trực tiếp đoạn sóng này với đoạn sóng trước đó.

## 2. Khối thử

Với mỗi kênh và mỗi giây, lấy 1, 2 hoặc 4 giây gần nhất làm mẫu, rồi tìm mẫu đó trong phần còn lại của 16 giây quá khứ (không chồng lên mẫu) bằng tương quan chéo chuẩn hóa. Giữ hai số:

- giá trị khớp cao nhất;
- giá trị khớp cao nhất ở từng phần ba của quá khứ, rồi lấy số nhỏ nhất. Số này chỉ cao khi mẫu lặp lại **suốt** đoạn.

Tính trên cả tín hiệu và sai phân bậc một ở 64 Hz (bộ lọc chỉ dùng quá khứ, trễ 0,16 giây), nên mỗi kênh có 12 số. Tương quan chuẩn hóa không đổi khi biên độ của người mới lớn hơn hay nhỏ hơn. Chỉ dùng quá khứ.

Có thể coi đây là một **đồ thị theo thời gian**: nút là các đoạn sóng, cạnh là độ giống nhau, thay cho đồ thị cố định giữa điện cực của paper gốc.

| Bản | Đầu vào | Để làm gì |
|---|---|---|
| `plain` | Phổ 10 dải | Mốc |
| `rep` | Phổ + 12 số lặp lại | **Bản chính** |
| `rep_only` | Chỉ 12 số lặp lại | Xem riêng khối này mạnh tới đâu |

Cùng mạng, cùng nhãn 128 giây, cùng công thức 30 epoch của mạng phổ, seed 7, 11, 23. Helsinki 10 nhóm bé, CHB-MIT bỏ từng người.

**Bộ phát hiện tham khảo** (chỉ Helsinki, để chẩn đoán): cây tăng cường trên từng kênh, đặc trưng 16 giây, train bằng nhãn của cả bản ghi, lấy trung bình trượt 32 giây rồi lớn nhất qua các kênh, 10 nhóm bé. Hai bộ đặc trưng: chỉ phổ, và phổ + lặp lại. Mục đích là biết khoảng cách tới 0,99 do **đặc trưng** hay do **cách train**.

## 3. Quy tắc

- **`rep` được nhận** khi S tăng ít nhất 3 điểm so với `plain` trên Helsinki, tăng ở ít nhất 2/3 seed, AUROC không giảm, và trên CHB-MIT S không giảm quá 2 điểm. **Nói chắc** chỉ khi khoảng 95% theo người không chứa 0.
- Độ dài mẫu, độ dài quá khứ và tần số lấy mẫu đã chốt, không chỉnh sau khi thấy số.
- Bộ tham khảo và AUC của từng đặc trưng chỉ để chẩn đoán, không dùng để chọn mạng.
- Hai bộ dữ liệu đã được nhìn nhiều lần. Nếu đạt, bước tiếp là chạy một lần trên Siena và gắn cùng khối vào EEGNet để xem lợi ích có riêng cho mạng phổ không.

## 4. Hai phép kiểm tra tiếp theo

Viết 01:50, sau khi có số Helsinki của mục 5, trước khi có số CHB-MIT, EEGNet và Siena.

**EEGNet gắn cùng khối, Helsinki** (`scripts/spectral/repetition_eegnet.py`): `eegnet` và `eegnet_rep` cùng nhãn, 30 epoch, 3 seed, 10 nhóm bé.

- `eegnet_rep` hơn `eegnet` ít nhất 3 điểm: khối có ích cho cả mạng khác, tức đóng góp nằm ở **khối**.
- `rep` hơn `eegnet_rep` và khoảng 95% trên 0: cách ghép với phổ cũng có phần đóng góp.
- Ngược lại: chỉ được nói khối lặp lại có ích, không được nói mạng phổ là nền tốt hơn EEGNet khi cả hai có khối.

**Siena, chạy một lần, chỉ khi CHB-MIT đạt mục 3:** `plain`, `rep`, `rep_only`, bỏ từng người, 3 seed, không đổi tham số nào.

- **Lặp lại được:** S của `rep` hơn `plain` ở cả 3 seed và khoảng 95% trên 0.
- **Cùng chiều, chưa chắc:** S trung bình tăng và tăng ở ít nhất 2/3 seed.
- **Không lặp lại:** còn lại.

## 5. Kết quả Helsinki

46 bé có cơn, 3 seed. Số: `results/spectral/repetition/helsinki/`.

| Bản | Tham số | S | S @1 báo giả/giờ | FA/h | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|
| `plain` | 9.657 | 43,2 | 42,8 | 0,83 | 71,3 |
| `rep_only` | 9.513 | 46,5 | 45,4 | 0,99 | 75,0 |
| **`rep`** | 9.873 | **50,4** | **49,0** | 0,95 | **77,2** |

| Phép so | Từng seed | Chênh S (khoảng 95%) | Chênh AUROC |
|---|---|---|---|
| **`rep` − `plain`** | 5,2; 9,0; 9,8 | **+7,2 (1,5 đến 12,8)** | **+5,9 (2,8 đến 8,9)** |
| `rep_only` − `plain` | −1,3; 2,1; 5,9 | +3,3 (−3,6 đến 10,3) | +3,7 (0,0 đến 7,5) |

- **Đạt phần Helsinki của quy tắc.** Còn phải chờ CHB-MIT.
- 18 bé tăng, 12 bé giảm, 16 bé không đổi. Phần tăng dồn nhiều vào vài bé (eeg76, eeg77, eeg71, eeg7).
- Không phải nhờ nhìn lâu hơn: thêm năng lượng phổ 16 giây trước đây cho −0,9 ([cửa sổ dài](thu-nghiem-cua-so-dai-2026-12-28.md)).
- So với benchmark: hơn TCN 15,2 điểm (5,4 đến 25,0), EEGNet 19,3 (8,8 đến 29,9), Lite 19,1 (12,3 đến 26,0), DeepConvNet 23,3 (13,9 đến 32,7; 2 seed), DTDGC 14,6 (6,6 đến 22,6; seed 7). Các mạng benchmark dùng công thức train khác, nên đây là so cả hệ thống, không phải riêng khối.

**Bộ tham khảo (cây tăng cường, nhãn cả bản ghi), AUC theo bé:**

| Đặc trưng | Trung vị, nhãn đa số | Trung vị, giây cả ba đồng ý |
|---|---:|---:|
| Phổ | 0,841 | 0,880 |
| Phổ + lặp lại | 0,849 | 0,908 |

**Đính chính mục 1 (02:15):** con số 0,992 của SVM có vẻ cao do cách tính. [U-NeXt](https://arxiv.org/html/2610.32811) chấm lại SVM này (bản bỏ từng bé) trên Helsinki và được AUC **0,908**, độ nhạy theo cơn 70,7% ở 1,04 báo giả/giờ. Trang đó không ghi AUC tính theo bé hay gộp. Lấy AUC gộp mọi bé, chỉ trên các giây cả ba người đọc đồng ý, trung bình trượt 32 giây:

| Bản | AUC gộp | AUC trung vị theo bé (38 bé) |
|---|---:|---:|
| DTDGC (seed 7) | 0,611 | 0,718 |
| EEGNet (benchmark) | 0,669 | 0,741 |
| TCN (benchmark) | 0,779 | 0,845 |
| `plain` | 0,700 | 0,880 |
| **`rep`** | **0,862** | 0,879 |
| Cây tăng cường, phổ + lặp lại, nhãn cả bản ghi | 0,894 | 0,908 |

Các bản mạng gộp 3 seed, trừ DTDGC. Khối lặp lại làm điểm số **so được giữa các bé với nhau** (AUC gộp tăng mạnh), còn thứ hạng trong từng bé gần như không đổi. Điều này hợp với việc tương quan chuẩn hóa không phụ thuộc biên độ. Bảng này để chẩn đoán, không dùng để chọn mạng.

## 6. Kết quả CHB-MIT: không đạt

23 người, 3 seed. Số: `results/spectral/repetition/chb/`.

| Bản | S | S @1 báo giả/giờ | FA/h | AUROC 10 giây |
|---|---:|---:|---:|---:|
| **`plain`** | **71,8** | **74,8** | 1,02 | **86,8** |
| `rep` | 65,4 | 66,6 | 1,00 | 85,3 |
| `rep_only` | 29,8 | 30,3 | 0,95 | 69,0 |

- `rep` − `plain`: **−6,4 (−12,6 đến −0,2)**, từng seed đều giảm.
- **Không nhận khối này làm bản chung**, vì quy tắc cho phép CHB-MIT giảm tối đa 2 điểm. Không chạy Siena theo mục 4.
- Mất nhiều nhất ở chb01, chb11, chb12, chb20. Chưa biết nguyên nhân. Xem mục 7.

## 7. Vì sao khối này hại CHB-MIT

Đo AUC của từng đặc trưng riêng lẻ trên cả bản ghi, không train mạng. Số: `results/spectral/repetition/chb/feature_look.npz`.

| Bộ | Đặc trưng lặp lại (12 số), AUC trung vị theo ca | Cách gộp kênh |
|---|---|---|
| Helsinki | 0,54 đến 0,77 | lớn nhất, trung bình trượt 32 giây |
| CHB-MIT | 0,26 đến 0,48 | lớn nhất, trung bình trượt 10 giây |
| CHB-MIT | 0,25 đến 0,50 | trung bình, trung bình trượt 10 giây |

- AUC dưới 0,5 nghĩa là chiều ngược lại: trên CHB-MIT, sóng trong cơn thường **ít** lặp hơn nền của chính người đó. Ở trẻ sơ sinh, sóng trong cơn lặp nhiều hơn.
- Chiều này còn khác nhau giữa người với người: đặc trưng tốt nhất trên Helsinki (`diff1best`) có AUC từ 0,09 (chb10) đến 0,81 (chb11). Mạng học chiều của người train rồi áp sai cho người mới.
- Không phải do nền dùng để train quá sạch: tỉ lệ giây nền có độ lặp cao ở đoạn train (0,51) và đoạn test (0,59) khá gần nhau.
- Vậy đây là dấu hiệu **phụ thuộc tuổi**, không phải dấu hiệu chung của cơn. Bài báo chỉ nên dùng nó cho trẻ sơ sinh, hoặc trong một mạng mà nhánh khác bù được.

## 8. EEGNet gắn cùng khối, Helsinki

Cùng nhãn, 30 epoch, 3 seed, 10 nhóm bé. Số: `results/spectral/repetition/helsinki/`.

| Bản | S | AUROC 10 giây |
|---|---:|---:|
| `eegnet` | 26,7 | 63,9 |
| **`eegnet_rep`** | **47,7** | 74,3 |
| `rep` (mạng phổ có khối) | 50,4 | 77,2 |

| Phép so | Từng seed | Chênh S (khoảng 95%) |
|---|---|---|
| **`eegnet_rep` − `eegnet`** | 22,7; 20,1; 20,4 | **+21,1 (10,8 đến 31,3)** |
| `rep` − `eegnet_rep` | 3,8; 1,1; 2,9 | +2,6 (−2,2 đến 7,5) |
| `tri` − `eegnet_rep` | 4,1; −3,1; −0,1 | +0,3 (−6,1 đến 6,7) |

- Theo quy tắc mục 4: **khối có ích cho cả mạng khác**, nên đóng góp nằm ở khối.
- **Không** được nói mạng phổ là nền tốt hơn EEGNet khi cả hai đều có khối: khác biệt chưa chắc.
