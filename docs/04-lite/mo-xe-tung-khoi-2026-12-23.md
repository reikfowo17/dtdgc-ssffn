# Mổ xẻ từng khối của DTDGC và DTDGC-Lite, đối chiếu ngoài động kinh

23/12/2026. Bổ sung cho [phân tích kiến trúc](../03-paper-goc/phan-tich-kien-truc-dtdgc.md) và [đối chiếu 13 bài EEG](../01-tai-lieu-lien-quan/doi-chieu-kien-truc-va-huong-cai-tien-2026-12-22.md). Hai tài liệu đó chỉ xét bài về động kinh. Tài liệu này hỏi: các lĩnh vực có cùng bài toán (nhận từ khóa, âm thanh, giấc ngủ, chuỗi thời gian, giao tiếp não-máy) đã học được gì về từng loại khối, và số liệu của ta có khớp không.

Mọi phép đo ở đây là thăm dò, làm sau khi đã thấy kết quả test. Chưa số nào thay được bảng trong bài.

## Kết luận

1. **Đồ thị gần như không làm gì trong DTDGC.** Bỏ truyền tin giữa các kênh làm điểm số thay đổi ít hơn nhiều so với đổi seed.
2. **Lite hưởng lợi nhiều nhất khi gộp seed.** Trung bình điểm của 3 seed tăng độ nhạy ở CP thêm 8,9 điểm (1 báo giả/giờ, W-EWMA). Bốn mô hình kia không tăng rõ. Một phần điểm yếu của Lite ở CP vì thế là nhiễu do khởi tạo.
3. **Sau khi trung bình seed, Lite có AUROC cao nhất ở PS và CP, nhưng vẫn không phát hiện nhiều cơn hơn baseline.** DeepConvNet vẫn bắt được nhiều cơn nhất.
4. Các lĩnh vực khác đạt tiến bộ ở báo giả thấp chủ yếu nhờ **cách chọn mẫu nền và chuẩn hóa**, ít khi nhờ thêm khối.

## Từng khối

| Khối | Bằng chứng của ta | Lĩnh vực khác | Đánh giá |
|---|---|---|---|
| Cổng kênh (theo phương sai) | Nhân đôi biên độ làm FPR tăng từ 5% lên 36–53% ở cả 6 mô hình, nên cổng không chống được thay đổi biên độ | PCEN chia năng lượng cho mức nền gần đây của từng kênh | Giữ. Vấn đề biên độ phải xử lý chỗ khác |
| Nhánh không gian nhiều cỡ kernel | Bỏ đi: AUROC giảm 4–7 điểm, mức giảm lớn nhất (1 seed, chưa chắc) | Nhiều cỡ kernel là chuẩn chung ở chuỗi thời gian | Giữ |
| CWT 150 thang, biên độ thô | Log phổ làm AUROC giảm ở 6 ca (PS 95,3 → 94,6; CP 92,1 → 89,0) | Bộ lọc học được không hơn đều bộ lọc cố định | Giữ. Không đáng thay bằng SincNet hay LEAF |
| Nhúng nút `Linear(256, 64)` | Điểm phụ thuộc vị trí trong cửa sổ; bản tích chập không cho lợi ổn định | Chống răng cưa tăng độ ổn định của CNN ảnh khoảng 2 điểm | Yếu về nguyên lý, nhưng sửa chưa thấy lợi |
| Đồ thị hai topology | Bỏ đi, tương quan điểm 0,995–0,999 ở PS | STID không dùng đồ thị vẫn thắng các mạng đồ thị | **Không có bằng chứng là cần** |
| Cross-attention SSFFN | DTDGC: bỏ đi giảm 1,1 điểm, khoảng [−6,2; 4,0] | Không tìm được bài đối chứng độc lập cho thấy nó hơn phép nối | Chưa rõ |
| Hai nhánh | Bỏ nhánh phổ giảm 2–3 điểm, bỏ nhánh không gian giảm 4–7 điểm | Khi học chung, một nhánh có thể lấn át nhánh kia | Cần báo cáo từng nhánh riêng |
| Lớp `project` / conv kênh | Conv kênh giảm 81% tham số mà AUROC không giảm | | Phần cải tiến chắc nhất |
| Đầu 5 giây (Lite) | Tăng xếp hạng ở PS, giới hạn logit, dao động theo seed | Giấc ngủ: ngữ cảnh có lợi rồi bão hòa | Giữ, nhưng cần trung bình seed |

## Bỏ đồ thị

Chạy trên Kaggle, seed 7, 6 ca CHB-MIT. Cùng số tham số và cùng trọng số ban đầu. Cách làm đã ghi trước trong [kế hoạch thử nghiệm](../03-paper-goc/thu-nghiem-bo-do-thi-va-duong-tat-2026-12-23.md).

T là % giây có cơn vượt ngưỡng chỉ cho 0,1% nền của chính ca đó vượt qua.

| | PS AUROC | PS T gốc | PS T W-EWMA | CP AUROC | CP T gốc | CP T W-EWMA |
|---|---:|---:|---:|---:|---:|---:|
| Có đồ thị | 92,4 | 25,2 | 25,8 | 89,0 | 12,3 | 16,8 |
| Không đồ thị | 92,6 | 25,5 | 26,2 | 89,1 | 12,4 | 16,5 |

Tương quan hạng giữa điểm của hai mô hình trên cùng ca:

| | Có so với không đồ thị (cùng seed) | Seed 7 so với seed 11 (đều có đồ thị) |
|---|---:|---:|
| PS | 0,995–0,999 | 0,47–0,87 |
| CP | 0,91–0,96 | 0,30–0,64 |

**Phạm vi.** Phép thử chỉ bỏ truyền tin theo montage trong nhánh phổ. Nhánh không gian vẫn trộn kênh, nên không được viết "thông tin giữa các kênh là vô ích". Hai bản có chung trọng số ban đầu nên vốn đã giống nhau hơn hai seed khác nhau; bảng tương quan cho biết đồ thị đổi ít đến mức nào, không phải một kiểm định. Sáu ca và một seed: muốn viết vào bài phải chạy đủ 24 ca.

**Khớp với bên ngoài.**
- Dự báo giao thông: [STID](https://ar5iv.labs.arxiv.org/html/2208.05233) bỏ đồ thị, chỉ thêm nhãn định danh cho từng chuỗi, có sai số trung bình thấp nhất trên cả 5 bộ (PEMS04: 18,29 so với 18,97 của Graph WaveNet).
- Phát hiện bất thường: [Sarfraz và cộng sự](https://arxiv.org/html/2405.02678v3) cho thấy PCA vượt mạng đồ thị GDN về F1 theo điểm trên 4 bộ (SWaT 0,833 so với 0,810). Cũng bài đó, một mạng GCN-LSTM một lớp lại hơn GDN, nên bài phản đối độ phức tạp, không phản đối mọi đồ thị.
- Cảm xúc từ EEG: [CU-GCN](https://arxiv.org/pdf/2310.14165) báo cáo đồ thị theo khoảng cách, theo độ kết hợp và ngẫu nhiên không khác nhau đáng kể (đọc qua tóm tắt tìm kiếm, chưa đọc toàn văn).

## Nhiễu theo seed

Điểm của 3 seed (7, 11, 23) được lấy trung bình theo logit. "1 seed" là trung bình kết quả của ba lượt riêng. 23 người, khoảng t 95%, không chọn seed.

### AUROC và T, điểm gốc

| | PS AUROC, 1 seed → gộp | PS T | CP AUROC | CP T |
|---|---:|---:|---:|---:|
| DTDGC | 88,7 → 90,4 | 14,3 → 17,9 | 79,4 → 82,5 | 11,0 → 13,8 |
| **DTDGC-Lite** | 93,1 → **94,9** | 28,6 → **35,9** | 83,7 → **87,1** | 16,3 → **26,7** |
| EEGNet | 91,4 → 92,5 | 15,5 → 17,7 | 84,0 → 85,3 | 20,2 → 22,7 |
| DeepConvNet | 93,2 → 93,9 | 16,8 → 18,4 | 81,3 → 82,2 | 19,8 → 21,4 |
| TCN | 89,0 → 89,8 | 14,7 → 15,6 | 83,4 → 84,5 | 12,5 → 13,9 |

Lite gộp trừ baseline cũng gộp, AUROC:

| | PS | CP |
|---|---:|---:|
| − DTDGC | +4,5 [1,6; 7,4] | +4,6 [2,9; 6,2] |
| − EEGNet | +2,4 [1,3; 3,5] | +1,8 [−0,8; 4,4] |
| − DeepConvNet | +1,1 [0,3; 1,9] | +4,8 [1,6; 8,1] |
| − TCN | +5,1 [3,8; 6,5] | +2,5 [0,4; 4,7] |

Chưa hiệu chỉnh nhiều phép so.

### Phát hiện cơn, 1 báo giả/giờ

Ngưỡng chọn trên những người khác, làm mượt cố định 10 giây, lưới ngưỡng mịn. Vì quy trình gốc còn chọn cả độ mượt, các số này **không so trực tiếp được với bảng trong bài**. Độ nhạy là trung bình theo người; ngoặc là số cơn trên 174.

| W-EWMA | PS 1 seed | PS gộp | CP 1 seed | CP gộp | CP gộp − 1 seed |
|---|---:|---:|---:|---:|---:|
| DTDGC | 80,8 | 80,0 (100) | 68,5 | 71,7 (84) | +3,2 [−2,8; 9,2] |
| **DTDGC-Lite** | 74,3 | 78,3 (107) | 56,4 | 65,3 (82) | **+8,9 [2,1; 15,7]** |
| EEGNet | 82,0 | 80,1 (116) | 72,0 | 74,2 (84) | +2,2 [−1,3; 5,6] |
| DeepConvNet | 87,4 | 87,0 (140) | 74,4 | 75,2 (90) | +0,7 [−1,5; 3,0] |
| TCN | 79,0 | 80,5 (109) | 73,6 | 75,1 (88) | +1,4 [−0,8; 3,6] |

Với điểm gốc ở CP, gộp seed đưa Lite từ 39,7 lên 50,1 (+10,4 [3,3; 17,4]).

**Đọc thế nào**
- p của mức tăng này là 0,013 (W-EWMA) và 0,006 (điểm gốc). Sau hiệu chỉnh Holm cho 5 mô hình, p nhỏ nhất thành 0,06 và 0,03. Đây là dấu hiệu, chưa phải kết luận chắc.
- Gộp seed lấy lại khoảng một nửa phần Lite thua ở CP. Phần còn lại (−6 đến −10 điểm so với từng baseline) vẫn còn, nhưng khoảng tin cậy đều chứa 0.
- T cao mà số cơn phát hiện không cao có nghĩa là lợi thế của Lite nằm trong từng ca, còn ngưỡng không chuyển tốt giữa người. Điều này khớp với chẩn đoán trước.
- Ghép Lite + DeepConvNet + TCN không hơn riêng DeepConvNet (CP 76,2 so với 75,2; PS 86,7 so với 87,0). Ghép nhiều kiến trúc không phải lối thoát.
- Gộp 3 bản Lite là khoảng 1,12 triệu tham số, vẫn ít hơn một DTDGC (1,41 triệu), nhưng tốn gấp ba lần tính toán của Lite. Phải nói rõ nếu dùng.

**Khớp với bên ngoài.** [Fort và cộng sự](https://ar5iv.labs.arxiv.org/html/1912.02757) giải thích vì sao gộp seed có ích: mỗi lần khởi tạo dẫn tới một hàm khác hẳn. Trong EEG, [một đánh giá có kiểm soát 2026](https://arxiv.org/html/2610.32067v1) thấy hai lần khởi tạo ngẫu nhiên lệch nhau trung bình 0,030 và có khi tới 0,115 AUROC, cỡ bằng nhiều mức cải thiện được công bố. Chỉ báo cáo một seed là rủi ro thật.

## Tháo từng khối, huấn luyện lại trên máy

Seed 7, chia 6 phần theo người, 4.477 cửa sổ 1 giây (1.439 giây có cơn đầu), 10 epoch, lr 1e-3, batch 64. Cấu hình này khác benchmark chính, chỉ dùng để so các bản với nhau. "Lite" ở đây không có đầu 5 giây, vì dữ liệu là cửa sổ rời. AUROC là trung bình theo người; T@5% là % giây có cơn vượt ngưỡng chung cho 5% nền.

| Bản | Tham số | AUROC | Chênh so với bản đủ | T@5% |
|---|---:|---:|---:|---:|
| **DTDGC đủ** | 1.414.821 | 81,6 | | 47,0 |
| bỏ nhánh không gian | 1.413.309 | 74,9 | −6,8 [−15,1; 1,5] | 31,0 |
| bỏ nhánh phổ | 79.014 | 79,0 | −2,7 [−8,4; 3,1] | 35,0 |
| bỏ cross-attention | 1.414.821 | 80,6 | −1,1 [−6,2; 4,0] | 43,9 |
| thay cả SSFFN bằng phép nối | 1.414.821 | 80,6 | −1,1 [−3,5; 1,3] | 51,1 |
| đầu ra mean + max thay cho flatten | 1.400.933 | 84,2 | +2,5 [−0,8; 5,9] | 41,7 |
| **Lite đủ** | 273.065 | 83,6 | | 46,5 |
| bỏ nhánh không gian | 267.941 | 79,4 | −4,2 [−8,8; 0,5] | 33,1 |
| bỏ nhánh phổ | 82.626 | 81,2 | −2,3 [−6,9; 2,3] | 43,8 |
| thay cả SSFFN bằng phép nối | 273.065 | 80,0 | −3,5 [−10,0; 2,9] | 42,3 |
| *EEGNet* | 1.650 | 85,0 | | 51,2 |
| *DeepConvNet* | 275.577 | 84,5 | | 48,6 |

Ở các bản bỏ khối mà số tham số không đổi, trọng số của khối vẫn nằm trong mô hình nhưng không được dùng.

- **Mọi khoảng tin cậy đều chứa 0.** Một seed không đủ để kết luận khối nào cần. Bảng này chỉ dùng để chọn việc tiếp theo.
- Nhánh không gian có ước lượng mất mát lớn nhất ở cả hai mô hình, dù chỉ chiếm 1.512 tham số ở DTDGC và 5.124 ở Lite.
- Nhánh phổ chiếm 94% tham số của DTDGC. Bỏ nó, AUROC giảm khoảng 3 điểm và T giảm 12 điểm, tức là có ích nhưng rất đắt.
- Cross-attention và cả SSFFN không cho thấy lợi ích rõ ở DTDGC. Ở Lite, ước lượng nghiêng về phía có ích.
- Không bản nào có AUROC cao hơn EEGNet, mô hình chỉ có 1.650 tham số.

## Đầu vào và biên độ

- **PCEN** ([Wang và cộng sự](https://ar5iv.labs.arxiv.org/html/1607.05666)) giải đúng vấn đề của ta ở nhận từ khóa: cùng nội dung nhưng độ to khác nhau. Nó chia năng lượng từng kênh cho trung bình trượt nhân quả của chính kênh đó. Ở 0,1 báo giả/giờ, tỉ lệ bỏ sót giảm khoảng 14 điểm so với log-mel. W-EWMA cùng ý tưởng nhưng đặt ở đầu ra.
- PCEN không luôn tốt: [EfficientLEAF](https://ar5iv.labs.arxiv.org/html/2207.05508) thay PCEN bằng log kèm chuẩn hóa thì có tác vụ tăng 8,0 điểm, có tác vụ giảm 4,9. Bài này cũng kết luận bộ lọc học được không hơn đều bộ lọc mel cố định.
- **Căn chỉnh Euclid** ([Junqueira và cộng sự](https://arxiv.org/html/2401.10746v4)) nhân tín hiệu với ma trận làm trắng ước lượng từ chính người test, không cần nhãn. Bản dùng 24 lượt đầu tăng 4,3 điểm trung bình, riêng DeepConvNet tăng 6,7 (tưởng tượng vận động). Nó sửa cả biên độ lẫn tương quan kênh. Thử nghiệm của ta: [tài liệu riêng](../06-thu-nghiem-chung/thu-nghiem-can-chinh-euclid-2026-12-23.md). Rủi ro: nếu ước lượng lúc đang có cơn, cơn sẽ bị làm trắng mất; phải dùng đoạn nền đầu bản ghi.

## Chọn mẫu nền

[Hou và cộng sự](https://www.microsoft.com/en-us/research/uploads/prod/2020/04/ICASSP2020_Max_pooling_KWS.pdf) làm đúng thứ ta đang chạy trên Colab, ở bài toán nhận từ khóa, và cũng đo ở 1 báo giả/giờ:

- Chọn khung nền có điểm cao nhất, bỏ các khung lân cận, giữ tỉ lệ nền : từ khóa là 10 : 1, chọn lại theo mô hình hiện tại ở mỗi lô.
- Riêng bước này giảm bỏ sót 46% (GRU) và 23% (TCN) so với dùng toàn bộ nền. Chọn nền **ngẫu nhiên** thì kém hơn cả dùng toàn bộ.
- Khác biệt với ta: họ có 157 nghìn câu và chọn lại liên tục; ta chỉ đào một lần.

Bản `rand` trong [thử nghiệm nền khó](thu-nghiem-nen-kho-2026-12-22.md) đóng đúng vai đối chứng đó. Kết quả của ta không lặp lại lợi ích đó: với Lite, nền khó còn thua nền ngẫu nhiên, nên hướng này đã dừng.

## Ngữ cảnh thời gian và đầu ra

- Giấc ngủ: [S4Sleep](https://arxiv.org/html/2310.06715v3) tăng macro-F1 từ 0,749 lên 0,801 khi đi từ một lên 15 đoạn 30 giây. Ngữ cảnh có ích, và ở đó dài hơn ta nhiều.
- Phát hiện cơn: [SeizureTransformer](https://arxiv.org/html/2504.00336v3) dùng cửa sổ 60 giây và dự đoán từng thời điểm, F1 sự kiện 0,671 trên TUSZ so với 0,326 của DCRNN (mạng đồ thị). [DANCE](https://arxiv.org/html/2605.10688v1) dự đoán thẳng điểm đầu và cuối, F1 62,1% so với 58,0% của bài đứng nhì.
- Cả hai bài đều có dữ liệu lớn hơn nhiều. Với 1.439 giây có cơn, ta không có cơ sở để kỳ vọng cùng mức lợi. Để cho bài sau.

## Khái quát sang người mới

- [DomainBed](https://ar5iv.labs.arxiv.org/html/2007.01434): khi điều kiện như nhau, không thuật toán khái quát miền nào hơn huấn luyện thường quá một điểm trung bình.
- [SWAD](https://ar5iv.labs.arxiv.org/html/2102.08604): lấy trung bình trọng số dọc quá trình huấn luyện tăng 3,6 điểm (2,7 điểm so với bản họ tự chạy lại). Đây là cách rẻ để có một phần lợi ích của gộp seed mà không tốn thêm lúc chạy, nhưng cần tập validation để chọn đoạn lấy trung bình.
- [Rommel và cộng sự](https://arxiv.org/pdf/2206.14483): tăng cường dữ liệu EEG giúp nhiều nhất khi ít dữ liệu. Với giấc ngủ (chia theo người), lợi 5–12% ở tập nhỏ và chỉ 1–2% ở tập lớn. Xáo pha Fourier thường tốt nhất.
- Hai nhánh: [OGM-GE](https://arxiv.org/pdf/2203.15332) cho thấy trên CREMA-D, riêng âm thanh đạt 52,5% trong khi nối âm thanh với hình chỉ đạt 51,7%. Thêm nhánh có thể làm kém đi.

## Tăng cường dữ liệu, thử nhanh trên máy

Cùng cách chia và cửa sổ như bảng tháo khối, trung bình seed 7 và 11. "AUROC theo người" đo xếp hạng trong từng người; "AUROC chung" gộp mọi người dưới một thang điểm, nên phạt cả lệch thang điểm giữa người.

| | EEGNet, theo người | EEGNet, chung | DeepConvNet, theo người | DeepConvNet, chung |
|---|---:|---:|---:|---:|
| Gốc | 86,3 | 82,5 | 83,1 | 78,5 |
| Nhân biên độ ngẫu nhiên 0,5–2 | 84,0 (−2,3 [−3,8; −0,8]) | 82,0 | 76,4 (−6,7 [−11,1; −2,3]) | 75,1 |
| Xáo pha Fourier | 85,8 (−0,5 [−2,4; 1,4]) | 82,2 | 83,4 (+0,3 [−0,9; 1,5]) | 79,4 |
| Chia biên độ theo người | 85,0 (−1,3 [−6,6; 4,0]) | 90,8 | 82,8 (−0,2 [−8,0; 7,5]) | 85,6 |
| Căn chỉnh Euclid theo người | 88,4 (+2,1 [−1,7; 6,0]) | 92,3 | 85,7 (+2,6 [−3,2; 8,5]) | 86,5 |

- **Nhân biên độ ngẫu nhiên có hại ở cả hai mô hình.** Biên độ là thông tin thật để nhận ra cơn; dạy mô hình bỏ qua nó thì mất tín hiệu. Loại hướng này.
- **Xáo pha không giúp**, khác với giấc ngủ và BCI.
- Chia biên độ theo người chỉ sửa thang điểm chung, và phần đó gần như trùng với chuẩn hóa đầu ra như W-EWMA.
- Căn chỉnh Euclid còn lợi sau khi chuẩn hóa đầu ra, nhưng ở đây R được tính từ nền đã biết nhãn. Khi R chỉ tính từ 5 phút đầu và chấm trên bản ghi liên tục, cách này [không đạt](../06-thu-nghiem-chung/thu-nghiem-can-chinh-euclid-2026-12-23.md).

## Nên làm gì trước 25/12

| Ưu tiên | Việc | Chi phí | Điều kiện dừng |
|---|---|---|---|
| 1 | Không thử thêm nền khó và đường tắt 1 giây: cả hai đã xong và không đạt ([nền khó](thu-nghiem-nen-kho-2026-12-22.md), [đường tắt](../03-paper-goc/thu-nghiem-bo-do-thi-va-duong-tat-2026-12-23.md)) | 0 | Đã dừng |
| 2 | Tính lại bảng gộp seed bằng đúng quy trình của bài, cho **mọi** mô hình | CPU, dưới 1 giờ | Báo cáo dù kết quả ra sao |
| 3 | Bỏ đồ thị đủ 24 ca, 1 seed | GPU, cần bạn đồng ý | Không cần thắng, chỉ để nói về đồ thị |

Không nên: căn chỉnh Euclid và nhân biên độ ngẫu nhiên (đã thử, không đạt), đổi sang bộ lọc học được, đồ thị học được, transformer dài, hay ghép nhiều kiến trúc. Bằng chứng ở trên không ủng hộ, hoặc cần dữ liệu ta không có.

## Viết vào bài thế nào

- Có thể viết: Lite có chất lượng xếp hạng cao và ít tham số, nhưng dao động nhiều theo khởi tạo; gộp seed giảm được phần nào.
- Có thể viết, sau khi chạy đủ 24 ca: truyền tin theo montage không đóng góp đo được dưới cách chia sạch.
- Không viết: Lite phát hiện cơn tốt hơn baseline.
- Nếu gộp seed cho Lite thì phải gộp cho mọi baseline trong cùng bảng.

## Giới hạn

- Ngưỡng W-EWMA, ba seed và 24 ca này đã được nhìn nhiều lần. Mọi so sánh ở đây là hậu nghiệm.
- Phần tháo khối và tăng cường dữ liệu chấm trên cửa sổ 1 giây đã lấy mẫu, không phải bản ghi liên tục.
- Chưa đọc được toàn văn EEG-FM-Compass (trang chặn truy cập tự động), nên không dùng.
- Số của DANCE trên TUSZ và mức 1–2% của Rommel lấy từ văn bản bài; số 14 điểm của PCEN là lời văn, bài chỉ vẽ hình.
