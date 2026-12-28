# Mổ xẻ kiến trúc và thiết kế cải tiến

26/12/2026. Mục tiêu: bài tạp chí. Bổ sung cho [mổ xẻ từng khối](mo-xe-tung-khoi-2026-12-23.md) và [rà soát chuẩn hóa điểm số](../01-tai-lieu-lien-quan/ra-soat-chuan-hoa-diem-so-2026-12-21.md).

Chưa huấn luyện hay chấm điểm gì mới. Tài liệu dựa trên code, kết quả đã có, bài báo và hai phép tính từ công thức. Thiết kế ở mục 5 là giả thuyết.

> **Cập nhật 27/12/2026.** Thử A trên điểm số đã lưu không ủng hộ cổng chống nhiễm nền (mức trần chỉ +0,5 điểm) và không ủng hộ lớp ngữ cảnh dài đặt sau điểm số (+1,4 điểm, 2/5 mạng). Bỏ cổng khỏi thiết kế ở mục 5. Ngữ cảnh dài bên trong mạng chưa được thử. Số liệu: [kết quả thử A](../06-thu-nghiem-chung/thu-nghiem-foundation-model-2026-12-26.md#3-kết-quả).

## 1. Kết luận

1. **Điểm yếu lớn nhất có thể nằm ở đầu vào, không ở khối trộn.** Mạng chỉ thấy 1 giây (Lite: 5 đoạn 1 giây mã hóa riêng). Wavelet của paper ở dải delta và theta dài hơn cửa sổ đó.
2. **Mạng không biết nền của bệnh nhân.** Đầu vào chia cho thống kê của tập huấn luyện. W-EWMA chỉ sửa việc này ở điểm số cuối, khi thông tin theo kênh và tần số đã mất.
3. **Ngữ cảnh dài có bằng chứng ngoài mạnh nhất**, kể cả trên CHB-MIT với người mới (EPI-SPA Net). Đồ thị và phân rã phổ phức tạp có bằng chứng yếu.
4. **Ý lõi của SARON không mới.** Bằng sáng chế nộp năm 1999 đã dừng cập nhật nền khi có cơn. Khử nhiễu tiếng nói cũng làm vậy.
5. Hướng đề xuất: mạng gọn, đọc tín hiệu liên tục, có lớp tham chiếu nền ở mức đặc trưng và ngữ cảnh quá khứ khoảng 1 phút.

## 2. Hai phát hiện từ công thức

### 2.1 Wavelet dài hơn cửa sổ

Wavelet Morlet của paper (băng thông 3, tần số tâm 3) có biên độ dạng Gauss, độ lệch chuẩn 3,67/f giây. Bảng cho biết trung bình bao nhiêu phần năng lượng của wavelet nằm trong đoạn tín hiệu.

| Tần số | Độ lệch chuẩn | Cửa sổ 1 giây | Thêm 4 giây quá khứ |
|---:|---:|---:|---:|
| 2 Hz | 1,84 s | 29% | 65% |
| 4 Hz | 0,92 s | 52% | 76% |
| 6 Hz | 0,61 s | 66% | 83% |
| 10 Hz | 0,37 s | 79% | 90% |
| 20 Hz | 0,18 s | 90% | 95% |

- Ở 2 Hz, khoảng 70% wavelet rơi vào phần đệm số 0. Giá trị thu được phụ thuộc nhiều vào vị trí trong cửa sổ.
- Lớp nhúng `Linear(256, 64)` có trọng số riêng cho từng vị trí nên có thể học luôn hiệu ứng biên này. Điều đó khớp với phép đo cũ: dịch cửa sổ tối đa 0,375 giây làm điểm của DTDGC đổi khoảng gấp đôi EEGNet.
- **Giới hạn:** ta tính wavelet sau khi cắt cửa sổ. Paper không nói rõ thứ tự, nên không được viết rằng bản gốc mắc lỗi này. Chưa có thí nghiệm nào cho thấy sửa nó sẽ tăng kết quả.

### 2.2 Cơn dài làm phình nền của W-EWMA

Giả sử điểm số vượt mức cắt 3σ suốt cơn (trường hợp xấu nhất, τ = 900 giây):

| Độ dài cơn | σ tăng | Một điểm vốn có z = 6 còn lại |
|---:|---:|---:|
| 30 s | 1,14 lần | 5,2 |
| 60 s | 1,30 lần | 4,4 |
| 120 s | 1,70 lần | 3,2 |
| 300 s | 3,77 lần | 1,0 |

Bước cắt giữ được trung bình khá tốt nhưng không giữ được phương sai. Cơn 5 phút có thể che cơn tiếp theo. Đây là lý do cụ thể để thử ý SARON, nhất là trên Helsinki. Chưa đo xem điểm số thật có vượt 3σ lâu như vậy không.

## 3. Các bài khác dạy gì

### 3.1 Cùng hướng phát hiện cơn

| Bài | Phép tháo khối | Điều rút ra |
|---|---|---|
| [LookAroundNet](https://arxiv.org/html/2601.06016v1) | Thêm 64 giây **quá khứ**: F1 theo cơn 64,4 → 69,5 (TUSZ), 54,5 → 59,4 (Siena), 16,6 → 24,5 (SeizeIT), 16,1 → 23,1 (Kvikna) | Lợi trên cả bốn bộ, không cần tương lai. Riêng Siena, bản không ngữ cảnh dao động ±6,3 |
| [NeurDuo-EEG](https://arxiv.org/html/2609.38587v1) | CHB-MIT, AUC-PR: ngữ cảnh 30 giây 0,324, 10 phút 0,413. Xóa trạng thái giữa các đoạn: 0,307. Không tiền huấn luyện: 0,309. Bỏ attention giữa kênh: 0,340 | Gợi ý ngữ cảnh, tiền huấn luyện và trộn kênh có ích. Nhưng độ lệch giữa các fold tới ±0,17–0,19, lớn hơn mức tăng, nên bằng chứng trên CHB-MIT còn yếu |
| [CaMBRAIN](https://arxiv.org/html/2605.28792v1) | Giữ trạng thái so với xóa mỗi 5 giây: AUROC 88,9 so với 87,4. Chuẩn hóa đầu vào bằng trung vị và IQR của 5 giây quá khứ | Chuẩn hóa nhân quả ở đầu vào **đã có**. Bài chia file ngẫu nhiên, không phải CP |
| [EPI-SPA Net](https://doi.org/10.3389/frai.2026.1962680) | Bỏ đồ thị: 105 cơn thay vì 97. Bỏ phân rã wavelet: 103 cơn, AUROC 0,906 thay vì 0,886. **Thêm mạng thời gian thứ hai (tầm nhìn 511 giây) quanh các đoạn đã phát hiện: báo giả 6,51 → 0,66 mỗi giờ, nhưng số cơn 97 → 80** | Không khối nào trong mạng phát hiện khác biệt có ý nghĩa (p hiệu chỉnh ≥ 0,39). Chỉ mạng thứ hai có tác động rõ. Bài không so hai bản ở cùng mức báo giả |
| [Hogan](https://arxiv.org/html/2405.09911v1) | Một mạng chung cho từng kênh, lấy max qua các kênh. Thêm dữ liệu: MCC tăng tới 50%; mạng to hơn: tới 15% | Dữ liệu quan trọng hơn độ lớn mạng |
| [SeizureTransformer](https://arxiv.org/html/2504.00336v3) | Cửa sổ 60 giây, dự đoán từng thời điểm; tăng kích thước Transformer không tăng F1 đều | Cửa sổ dài, không cần mạng thật lớn |

Số trong các bài dùng luật chấm khác nhau, chỉ so trong cùng một bài.

### 3.2 Hướng khác, cùng vấn đề

| Lĩnh vực | Họ gặp gì | Họ làm gì | Áp vào ta |
|---|---|---|---|
| Nhận từ khóa ([PCEN](https://ar5iv.labs.arxiv.org/html/1607.05666)) | Cùng từ nhưng to nhỏ khác nhau | Chia năng lượng mỗi dải cho mức nền gần đây, học tham số cùng mạng. Ở 0,1 báo giả/giờ, bỏ sót giảm khoảng 14 điểm | Mẫu gần nhất cho lớp tham chiếu nền |
| Phát hiện tiếng chim ([Lostanlen](https://ar5iv.labs.arxiv.org/html/1905.08352)) | Nền thay đổi theo giờ và địa điểm | PCEN cộng nhánh phụ đọc thống kê nền 30 phút. Nhánh phụ không giúp nếu đứng một mình với log-mel | Nên thử riêng từng phần, không gộp ngay |
| Tiếng tim ([bài 2026](https://arxiv.org/html/2607.16220)) | Âm nền át tiếng bất thường | PCEN thay log-mel: F1 0,815 → 0,826, một seed | Ở tín hiệu sinh lý, mức lợi nhỏ hơn nhiều so với tiếng nói |
| Bất thường trong video ([bài 2026](https://arxiv.org/html/2608.24810)) | Cổng điều khiển trạng thái theo sự kiện | Ít dữ liệu: có cổng **kém hơn** (67,9 so với 76,6). Nhiều dữ liệu hơn: có cổng tốt hơn (70,2 so với 60,0) | Cổng học được dễ quá khớp. Ta nên dùng cổng ít tham số |
| Khử nhiễu tiếng nói ([IMCRA](https://numana.uni-koeln.de/sites/kunoth/user_upload/Mathematical_Foundations_Data_Analysis/SS19/Materials/IMCRA.pdf)) | Tiếng nói lọt vào ước lượng nhiễu nền | Tốc độ cập nhật giảm theo xác suất có tiếng nói; theo dõi giá trị **cực tiểu** để không bị kẹt | Đúng ý SARON, kèm sẵn cơ chế phục hồi |
| Trừ nền trong video ([ViBe](https://www.telecom.uliege.be/publi/publications/mvd/VanDroogenbroeck2014ViBe/)) | Chỉ cập nhật bằng điểm "nền" thì có thể kẹt mãi | Vẫn cho cập nhật một phần qua cơ chế phụ | Cảnh báo: dừng hẳn cập nhật là nguy hiểm |
| Giấc ngủ ([PSDNorm](https://arxiv.org/html/2503.04582)) | Phổ khác nhau giữa người | Lớp chuẩn hóa phổ trong mạng: 78,3 so với BatchNorm 77,6 | Lợi nhỏ, không nên kỳ vọng quá |
| Giao tiếp não-máy ([Wimpff](https://arxiv.org/html/2311.18520v2)) | Người mới | Dùng thống kê của người test trong BatchNorm: 57,4 → 64,3 | Lợi rõ, nhưng lớp ở đó cân bằng, còn cơn rất hiếm |

### 3.3 Tính mới của SARON

- [US 6549804](https://patents.google.com/patent/US6549804B1/en) (nộp 1999): dừng cập nhật nền khi tỉ số tín hiệu trên nền vượt ngưỡng, với đúng lý do ta nêu ở mục 2.2: nền phình ra làm bỏ sót các cơn sát nhau. Đã đối chiếu nguyên văn. Khác ta ở chỗ nền tính trên một chỉ số năng lượng của tín hiệu, không phải đặc trưng học được.
- Temko 2013: nền chỉ tính từ các xác suất dưới ngưỡng, theo ghi chú đọc toàn văn trước đây của nhóm.
- IMCRA 2003: tốc độ cập nhật đổi mềm theo xác suất có tín hiệu.

Vì vậy không viết "phương pháp mới" cho riêng quy tắc α_t = α₀·g(z_t). Phần có thể còn mới là đặt cổng này **ở mức đặc trưng, huấn luyện cùng mạng**, và đo ở mức báo giả cố định trên người mới. Sáu lượt tìm (PCEN cho EEG, chuẩn hóa có cổng, nền của bệnh nhân trong mạng, mạng so sánh với nền) chưa ra bài nào làm đúng tổ hợp đó. Điều này chưa chứng minh là không có.

## 4. Từng khối của ta: giữ, bỏ hay đổi

| Khối | Bằng chứng | Quyết định |
|---|---|---|
| Đầu vào 1 giây | Mục 2.1; ngữ cảnh có lợi ở 3 bài | **Đổi:** lọc trên tín hiệu liên tục, có phần quá khứ |
| Chuẩn hóa bằng thống kê tập huấn luyện | Nhân đôi biên độ làm báo nhầm tăng từ 5% lên 36–53% ở cả 6 mạng | **Đổi:** thêm tham chiếu nền của bệnh nhân, vẫn giữ biên độ gốc |
| Cổng kênh theo phương sai | 684 tham số, dùng phương sai thô nên nhạy với biên độ | **Bỏ**, lớp tham chiếu nền thay vai trò này |
| Nhánh không gian nhiều kernel | Bỏ đi: AUROC −4 đến −7 (1 seed) | **Giữ** làm lõi |
| Nhánh phổ 150 thang | Phần lớn tham số; bỏ đi: AUROC −2 đến −3; ở EPI-SPA, bỏ wavelet không làm kém đi có ý nghĩa | **Thu nhỏ** thành vài bộ lọc dải, lấy năng lượng |
| `Linear(256, 64)` | Phụ thuộc vị trí; bản tích chập đã thử không lợi rõ khi vẫn ở cửa sổ 1 giây | **Bỏ** theo nhánh phổ |
| Đồ thị | Bỏ đi, điểm gần như không đổi (6 ca) | **Bỏ** |
| Trộn kênh bằng conv 1×1 | Giảm 81% tham số, AUROC không giảm | **Giữ** |
| Cross-attention SSFFN | Trục 64 của nhánh phổ không phải thời gian nhưng bị xử lý như thời gian; bỏ đi −1,1 [−6,2; 4,0] | **Bỏ**, nối thẳng |
| Đầu ngữ cảnh 5 giây | Tăng xếp hạng ở PS, nhưng LayerNorm ép trần logit; bỏ LayerNorm thì nền lại nổ | **Đổi:** tích chập nhân quả dài hơn, đầu vào đã theo tỉ số với nền |

## 5. Thiết kế đề xuất

```
EEG liên tục, 18 kênh
  → [1] Bộ lọc thời gian nhiều cỡ, có quá khứ, chung cho mọi kênh
  → năng lượng E(kênh, bộ lọc, giây)
  → [2] Tham chiếu nền có cổng: log(E/B), kèm log E gốc
  → [3] Trộn kênh 1×1
  → [4] Tích chập nhân quả giãn, nhìn lại khoảng 64 giây
  → điểm số mỗi giây ──(điểm của giây trước)──→ cổng ở [2]
```

**[1] Bộ lọc thời gian.** Kernel dài từ khoảng 0,1 đến 2 giây, đủ chứa vài chu kỳ theta. Tín hiệu đã lọc 0,5–50 Hz nên có thể hạ xuống 128 Hz để giảm tính toán.

**[2] Lớp tham chiếu nền có cổng,** phần chính của thiết kế. Với mỗi kênh c và bộ lọc f:

- Nền: `B_t = (1 − a_t)·B_{t−1} + a_t·E_t`
- Đầu ra: `log(E_t + ε) − log(B_{t−1} + ε)`, chỉ dùng nền trước giây t
- Tốc độ: `a_t = a₀·[g_min + (1 − g_min)·(1 − p_{t−1})]`, p là xác suất cơn của giây trước
- `g_min > 0` nên nền không bao giờ đóng băng hẳn
- Phục hồi: nếu mức cực tiểu trong vài phút gần đây cao hơn hẳn B thì kéo B lên theo mức đó. Đây là ý của IMCRA.

Giữ cả `log E` vì biên độ mang thông tin thật: nhân biên độ ngẫu nhiên khi huấn luyện từng làm AUROC giảm 2,3 và 6,7 điểm.

**[4] Ngữ cảnh.** Chỉ quá khứ, không thêm độ trễ. Bắt đầu bằng tích chập giãn vì ít tham số. Mamba chỉ thử sau, nếu ngữ cảnh dài có lợi.

### Khác gì các thử nghiệm đã thất bại

| Đã thất bại | Vì sao lần này không trùng |
|---|---|
| Phổ log | Lần đó chỉ lấy log, không trừ nền của bệnh nhân |
| Căn chỉnh Euclid 5 phút đầu | Lần đó dùng một ma trận cố định; ở đây nền cập nhật liên tục, theo từng dải |
| Nhúng tích chập | Lần đó cửa sổ vẫn 1 giây |
| Bỏ LayerNorm | Lần đó đầu vào chưa được đưa về tỉ số với nền |

Đây là lý do để thử, không phải bằng chứng sẽ thành công.

### Huấn luyện hai giai đoạn

Với rất ít cơn, huấn luyện cả mạng trên chuỗi 64 giây dễ học thuộc. Cách an toàn hơn:

1. Huấn luyện khối [1]–[3] trên từng giây như hiện nay.
2. Đóng băng, rồi huấn luyện khối ngữ cảnh [4] với ít tham số.

Điểm dễ sai: nếu [4] học trên chính những người mà [1]–[3] đã học, điểm số đầu vào của nó đẹp giả tạo. [Một bài về EEG sau ngừng tim](https://arxiv.org/html/2603.25923v1) mô tả đúng lỗi này: kết quả kiểm định bị thổi phồng, còn tập test độc lập giảm mạnh. Phải tách người nguồn thành hai nhóm, hoặc cho [4] học từ điểm của những người bị giữ lại.

Cổng ở [2] chỉ nên có hai hoặc ba tham số chung, không phải một mạng con.

### Dữ liệu huấn luyện

Bộ nhớ đệm hiện chỉ lưu đoạn 1 hoặc 5 giây rời nhau. Thiết kế này cần đoạn liền khoảng 64 giây trước mỗi nhãn và mức nền ban đầu tính từ phần ghi trước đó. Số giây **có nhãn** giữ nguyên, phần thêm chỉ là EEG quá khứ. Mọi mạng so sánh phải được dùng cùng phần quá khứ này.

## 6. Thứ tự thử và điều kiện dừng

| Bước | Câu hỏi | Cách làm | Dừng khi |
|---|---|---|---|
| 0 | Cơn có làm bẩn nền không? | Điểm đã lưu: W-EWMA, Temko, SARON, và bản lý tưởng bỏ hẳn các giây có cơn khỏi nền | Bản lý tưởng không hơn W-EWMA → bỏ cổng |
| 0b | Nhìn lại lâu có giúp không? | Điểm mỗi giây đã lưu: mạng nhân quả nhỏ đọc chuỗi điểm, học từ người khác. Chạy cho cả 5 mạng, so ở **cùng** mức báo giả | Không hơn làm trơn 10 giây ở mạng nào → giảm kỳ vọng ở bước 2 |
| 1 | Cửa sổ dài có lợi không? | EEGNet và lõi mới, 1 so với 5 giây tín hiệu liền | Cả hai không tăng → xem lại mục 2.1 |
| 2 | Ngữ cảnh bao lâu? | 5, 16, 64 giây quá khứ | Lấy mức ngắn nhất không kém rõ |
| 3 | Lớp nền có lợi không? | Thống kê tập huấn luyện, nền nhân quả, nền có cổng | Không hơn W-EWMA đặt ở đầu ra → bỏ |
| 4 | Mạng mới hay lớp mới? | Gắn cùng ngữ cảnh và lớp nền vào EEGNet, DeepConvNet | EEGNet được lợi ngang → đóng góp là **lớp**, không phải mạng |
| 5 | Có đứng vững không? | Chốt thiết kế, đủ ca, 3 seed, rồi một bộ chưa đụng tới | |

- Bước 0 và 0b chạy trên CPU, không cần huấn luyện lại mạng nào. Bước 0b dùng nhiều nhãn của người nguồn hơn benchmark chính, nên phải báo cáo riêng. Nó cũng mắc điểm chưa nested hoàn toàn giống bước chọn ngưỡng.
- Bước 1–4 chạy trên vài ca phát triển chốt trước, một seed.
- Đo chính: độ nhạy theo người ở 1 báo giả/giờ, CP, ngưỡng lấy từ người khác. AUROC là đo phụ, vì Lite từng có AUROC cao mà phát hiện cơn vẫn thua.
- Đi tiếp khi hơn **cả** EEGNet và DeepConvNet, không chỉ hơn DTDGC.
- CHB-MIT đã bị nhìn nhiều lần. Xác nhận cuối cần bộ mới. [Siena](https://physionet.org/content/siena-scalp-eeg/1.0.0/) tải tự do: 14 người lớn, 47 cơn, khoảng 128 giờ, 512 Hz. Bộ này nhỏ nên khoảng tin cậy sẽ rộng.

## 7. Đánh giá thẳng

- **Mạnh:** nhắm đúng hai điểm yếu đo được; ít tham số; mỗi phần có tiền lệ ngoài; bước 4 cho kết luận dùng được dù mạng mới có thắng hay không.
- **Rủi ro lớn nhất:** chỉ có 1.439 giây có cơn ở CP, nên ngữ cảnh dài dễ học thuộc.
- **Rủi ro thứ hai:** nếu mạng cho điểm thấp trong cơn, cổng không đóng và nền vẫn bẩn. Cổng cũng có thể đóng nhầm khi gặp nhiễu kéo dài.
- **Rủi ro về tính mới:** từng mảnh đều đã có. Bài phải bán được tổ hợp và phép đo, không bán từng mảnh.
- **Tên gọi:** khi bỏ đồ thị và SSFFN thì đây không còn là DTDGC. Cần tên mới, còn DTDGC-SSFFN là điểm xuất phát và baseline.
- **Tiền huấn luyện** để giai đoạn sau. Nó cần dữ liệu lớn và phải áp cho cả baseline.

## Chưa xác minh

- Số ngữ cảnh của LookAroundNet và các số NeurDuo 0,413, 0,307, 0,324, 0,340 đã đối chiếu với trang gốc. Các số của EPI-SPA Net, PSDNorm, Wimpff và Hogan (dữ liệu, max qua kênh) cũng đã đối chiếu. Số còn lại (tháo khối của CaMBRAIN, SeizureTransformer, Lostanlen và NeurDuo không tiền huấn luyện) lấy qua bản trích tự động. Phải đối chiếu bảng gốc trước khi đưa vào bài.
- NeurDuo chia CHB-MIT theo ca; chưa rõ chb01 và chb21 có nằm chung fold không.
- Trang Temko 2013 chặn truy cập tự động hôm nay, nên chưa đọc lại nguyên văn.
- ALARM-Net (TUSZ 2026) có tầng hai lọc báo giả, rất gần bước 0b, nhưng medRxiv chặn truy cập tự động. Cần tải tay để đọc.
- Bài chú ý kênh hai nhánh (Neural Computing and Applications 2026) cũng gần DTDGC, chưa đọc được toàn văn.
- Bài EPI-SPA Net không nói rõ mạng thời gian thứ hai có nhìn tương lai hay không.
- Chưa ước lượng thời gian chạy của mạng mới.
