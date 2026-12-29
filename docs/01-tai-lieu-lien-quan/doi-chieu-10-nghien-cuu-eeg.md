# Phát hiện cơn trên EEG: đối chiếu 10 nghiên cứu với DTDGC-SSFFN

20/12/2026 · [Tiến độ hiện tại](../00-tien-do/tien-do-hien-tai.md) · [Kết quả CP của nhóm](../99-luu-tru/tien-do-cp-2026-12-20.md) · [Đối chiếu cách tách người, lấy mẫu cơn và học kênh](danh-gia-cp-va-hoc-kenh-eeg.md)

**Lian và Wen là đối chứng gần nhất về câu hỏi lâm sàng.** Họ kiểm tra bệnh nhân mới trên CHB-MIT liên tục và báo cả số cơn phát hiện được, số báo giả và độ trễ. **Ma là đối chứng kiến trúc.** Còn để kiểm tra lợi ích của ngữ cảnh, thí nghiệm tách quá khứ và tương lai của LookAroundNet hữu ích nhất.

Đây là tổng quan chọn lọc về phát hiện cơn đang diễn ra trên EEG da đầu. Năm nhóm đọc theo chủ đề: EEG liên tục, đồ thị, ngữ cảnh đa thang, các bài có accuracy cao và EEG sơ sinh. Số bên dưới do tác giả từng bài công bố. Với Tiwary và Lian, phần Methods và bảng được đọc qua văn bản của nhà xuất bản do công cụ tìm kiếm lập chỉ mục. Những chi tiết chưa xác định được ghi riêng.

## Đọc các kết quả theo đúng đơn vị

| Phép đo | Câu hỏi | Ví dụ |
|---|---|---|
| Phân loại cửa sổ | Đoạn ngắn này có cơn không? | Ma, Ye, Tang |
| Phân loại đoạn có sẵn biên | Khi biết đoạn bắt đầu và kết thúc ở đâu, nhãn của cả đoạn là gì? | Tiwary, Bảng 4 |
| Cảnh báo liên tục | Không biết biên cơn khi dự đoán, phát hiện bao nhiêu cơn và báo nhầm bao nhiêu lần? | Lian, Bảng 8 |
| Chuyển viện | Mô hình học ở cơ sở khác hoạt động thế nào trên Helsinki? | Hogan, Bảng 2 và 3 |

Giữ riêng người test (LOSO hoặc LOPO) giải quyết vấn đề nhận diện người đã gặp. Vẫn cần hỏi người đó đóng góp những giờ EEG nào, có dùng nhãn đích để chỉnh ngưỡng không và thời điểm nào tính là báo động. Cửa sổ chồng trong cùng tập không tự tạo rò rỉ giữa train và test.

## 1. CHB-MIT trên bệnh nhân mới

### 1.1. Lian và Wen, ATSM-RAG, 2026

[International Journal of Neural Systems](https://doi.org/10.1142/S0129065727500390), §3.1.1, §3.3, §4.2.7–8, Bảng 8 · [Dữ liệu theo ca mà bài dẫn](https://doi.org/10.5281/zenodo.23072920).

- **Mô hình:** 22 kênh, 256 Hz, đoạn 2 giây không chồng. Conv1D chia sẻ giữa các kênh, kernel 3, 64 bộ lọc. Chiếu về 128 đặc trưng, qua ba khối Mamba rồi gộp trung bình và phân loại. Công suất tương đối các dải EEG điều khiển bước thời gian của Mamba. Trong V1, các thang thời gian cố định và mô hình học cách kết hợp chúng.
- **Chia tập:** 22 fold theo người, ghép `chb01` với `chb21`, bỏ `chb24`. Bộ ba lớp có 288 đoạn ictal, 1.440 đoạn nền cách cơn ít nhất 30 phút và 720 đoạn TUAB. Bản nhị phân chỉ dùng CHB-MIT, báo accuracy 99,62% ở §4.2.8. Đây là kết quả trên đoạn chọn lọc. Chưa xác nhận số đoạn từng lớp trong bản nhị phân.
- **Liên tục:** 633 EDF có đủ montage, 930,6 giờ, 165 cơn. Dùng mô hình giữ riêng người tương ứng. Chọn quy tắc báo động trên validation nguồn: ít nhất 4 trong 6 cửa sổ dương, gộp khoảng cách dưới 30 giây. Chỉ cần giao cơn, không nới biên. Phát hiện **149/165 cơn (90,3%)**, 2,4 báo giả/24 giờ, trễ trung vị 12,3 giây. Độ nhạy cửa sổ liên tục là 85,3%.
- **So với nhóm:** nhóm dùng 18 kênh, có `chb24`, chấm sau cơn đầu với dung sai ±30 giây và tính báo giả theo giờ nền. 2,4/24 giờ tương đương 0,10 mỗi giờ ghi theo đơn vị của bài. Khác mẫu số và luật chấm nên không lấy tỷ số với FA/h của nhóm. Khoảng cách hiệu năng công bố vẫn lớn, đáng kiểm tra bằng cùng luật báo động và validation nguồn.

### 1.2. Tiwary và cộng sự, attention với EMD và DWT, 2026

[Neural Computing and Applications](https://doi.org/10.1007/s00521-026-12518-w), §3.2–3.3, §4, §5.4, Bảng 4 và 8.

- **Mô hình:** 18 kênh, 256 Hz, cửa sổ 1 giây dịch 0,5 giây. Attention cân trọng số từng kênh trước hai nhánh phân rã mode thực nghiệm và wavelet rời rạc. Mỗi nhánh dùng hai Conv2D 3×3 với 32 rồi 64 bộ lọc, attention và gộp có trọng số. Nối hai vector trước lớp phân loại.
- **Chia tập:** LOSO, lấy validation từ nguồn, batch cân bằng hai lớp. Chưa xác nhận cách ghép `chb01/21` và số giờ test liên tục. Repo cũng có `channel_gate` trước hai nhánh, nhưng `channel_conv` là phép chiếu **sau** đồ thị, không phải attention phụ thuộc đầu vào.
- **Hai kết quả khác nhau:** Bảng 4 trung bình xác suất trong từng đoạn có sẵn biên, accuracy 91,63%, AUROC 0,93, recall 91,34%. Bảng 8 chạy tuần tự, ngưỡng 0,5, gộp cửa sổ dương liên tiếp, báo 0,30 ± 0,07 FA/giờ nền và trễ trung bình 3,22 giây trên cơn phát hiện được. Bảng này thiếu độ nhạy liên tục. **Không ghép 91,34% với 0,30 FA/h thành một điểm vận hành.**

### 1.3. Chung và cộng sự, CNN đa thang theo kênh, 2026

[Clinical and Experimental Pediatrics](https://e-cep.org/journal/view.php?number=20125555937), Methods 1–4, Results 2–3, Bảng 1 · [Phụ lục phương pháp, §2](https://e-cep.org/upload/media/cep-2026-01011-Supplementary-Methods.pdf).

- **Mô hình:** xử lý riêng 18 kênh ở 200 Hz, Conv1D song song kernel 3 và 5. Đoạn 2 giây, bước 0,5 giây cho ictal và test, 2 giây cho nền train. Tăng mẫu ictal và cân bằng 1:1. Lọc Savitzky–Golay, ghép khoảng trống dưới 30 giây, lọc độ dài tối thiểu rồi hợp nhất kênh.
- **Chia tập:** CHB-MIT 23 người và SNUBH 12 người. Đánh giá LOPO trên 26 người sau khi loại nhóm có cơn trung bình dưới 30 giây. Phụ lục nêu điều chỉnh ngưỡng theo bệnh nhân. Chưa rõ lượng nhãn đích cần cho thao tác này.
- **Đọc kết quả:** phần CHB-MIT báo 80,1% độ nhạy, 1,13 FA/h, trễ 8 giây. Đây là lý do nên báo riêng kết quả của nhóm theo độ dài cơn, giữ cả cơn ngắn trong phân tích chính. Hai mức 1,13 và 1,15 FA/h gần nhau không đủ để ghép hai nghiên cứu thành so sánh trực tiếp.

## 2. Vì sao accuracy 98–99% không trả lời được câu hỏi CP?

### 2.1. Ma và cộng sự, DTDGC-SSFFN, 2026

[Complex & Intelligent Systems](https://doi.org/10.1007/s40747-026-02358-5), Hình 3–5, phương trình 7–20, Experiment setup, Bảng 1 · [Trao đổi với tác giả](../03-paper-goc/phan-hoi-tac-gia.md).

Mỗi giây EEG có 18 kênh. Nhánh MAGSCN học đặc trưng tín hiệu, nhánh Morlet chia năm dải và truyền thông tin qua hai quan hệ ngang, dọc. Gộp trung bình qua nút rồi chiếu tuyến tính, kết hợp hai nhánh bằng attention và ModernTCN. Trong [bản tái lập](../../src/original/spectral_graph.py), hai ma trận kề dựng từ montage, không ước lượng lại theo clip.

Bài đánh giá theo từng bệnh nhân, học từ cơn đầu và kiểm tra trên dữ liệu sau đó. Riêng `chb01`, phản hồi tác giả mô tả gộp đợt cách nhau dưới một giờ, chọn 500 giây test gồm 400 giây không cơn. Không suy rộng danh sách file đó cho 24 ca. Bảng 1 báo accuracy nhị phân 99,44%. [Bản cài độc lập](../03-paper-goc/ket-qua-tai-lap-chb24.md) đạt 91,92% với LR 0,0001. Cấu hình ModernTCN và cách rút mẫu còn giả định. Kết quả này không đặt ra mục tiêu 99,44% cho CP.

### 2.2. Ye và cộng sự, CPRSCA-ResNet, 2025

[Frontiers in Neuroscience](https://doi.org/10.3389/fnins.2025.1693079), §2.1.1, §2.2.4, Bảng 4–5 · [Mã nguồn tác giả dẫn](https://github.com/biomedicalWarehouse/CPRSCA-ResNet).

EEG 18 kênh, 256 Hz, đoạn 3 giây. ResNet-34 chia kênh **đặc trưng** thành bốn nhóm, tích chập tách kênh với kernel 3, 5, 7, 9 và hai cơ chế attention CA, SE. Việc chia nhóm này khác cách V1 + Channel Conv chiếu các cặp dải tần và điện cực. V1 Full vẫn lấy trung bình qua điện cực.

| CHB-MIT | Accuracy (%) | Sensitivity (%) | F1 (%) |
|---|---:|---:|---:|
| Chia ngẫu nhiên 80:20 trong từng người, Bảng 4 | 99,12 | 99,12 | 99,10 |
| Giữ riêng từng người, Bảng 5 | 78,71 | 78,70 | 77,75 |

Chênh lệch accuracy **20,41 điểm phần trăm** trên cùng họ mô hình là bằng chứng về hai chế độ đánh giá. Chưa xác định bước trượt, chọn nền và nhóm mã trùng. Không suy ra rò rỉ từ chênh lệch này. Bảng 7 ghi sensitivity và F1 khác Bảng 5. Ở đây dùng Bảng 5 vì khớp §3.2.

### 2.3. Ren và cộng sự, CNN-Autoformer, 2025

[Biomedical Signal Processing and Control](https://doi.org/10.1016/j.bspc.2025.108896) · [Toàn văn](https://pmc.ncbi.nlm.nih.gov/articles/PMC12582383/), §2–4, Bảng 4–5.

CNN học quan hệ giữa 18 kênh, Autoformer dùng tự tương quan và phân rã chuỗi. Đoạn 4 giây ở 256 Hz, lọc 0,5–45 Hz. Bài mô tả tăng mẫu ictal ở train, chọn nền cân bằng và test không chồng. Thứ tự thao tác khi triển khai chưa xác minh.

Bảng 4 chia năm fold theo cơn **trong người**, accuracy 98,34%. Chưa rõ cách tạo năm fold cho ca có dưới năm cơn. Bảng 5 là thí nghiệm theo thời gian riêng, bỏ `chb16`, học từ 59 cơn, báo 115/115 cơn trên 877,63 giờ với 0,207 FA/h. Đây là đối chứng cho PS. Tách nguyên cơn vẫn cho phép mô hình thấy bệnh nhân đó trong train.

## 3. Đồ thị và ngữ cảnh thời gian

### 3.1. Tang và cộng sự, DCRNN tự giám sát, ICLR 2022

[Bài gốc](https://arxiv.org/pdf/2104.08336), §2–3, Bảng 2, phụ lục A, D, E · [Mã mô hình](https://github.com/tsy935/eeg-gnn-ssl/blob/main/model/model.py).

TUSZ v1.5.2, 19 điện cực. Hai **biến thể**: đồ thị khoảng cách Gaussian cố định hoặc đồ thị tương quan theo clip giữ ba láng giềng mạnh. Log-FFT mỗi giây, hai lớp DCGRU 64 chiều, chiếu trạng thái cuối mỗi nút rồi lấy logit lớn nhất. Khác DTDGC ở cả định nghĩa nút, tính động của cạnh và cách gộp nút.

Chia train và validation 90:10 theo người, loại năm người trùng khỏi test, còn 45. Đoạn 12 hoặc 60 giây không chồng, giảm nền train về 1:1. Tỷ lệ test dương lần lượt 10,9% và 14,7%. Sau tiền huấn luyện, AUROC cho đồ thị khoảng cách là 0,866 và 0,875, cho đồ thị tương quan là 0,861 và 0,850. Không có lý do từ bảng này để mặc định cạnh động luôn thắng cạnh tĩnh. AUROC đo trên clip dài, không phải độ nhạy cảnh báo.

### 3.2. Sverrisson và Guðmundsson, LookAroundNet, 2026

[Bản thảo arXiv v1](https://arxiv.org/html/2601.06016v1), §3.1–3.2, §4.3, Bảng 1, 2, 6.

CNN hai lớp, Transformer theo kênh và attention liên kênh. Dữ liệu 18 kênh, 128 Hz. TUSZ chia 579/53/43 người, Kvikna 254/36/49 người cho train/validation/test. Lấy mẫu theo người và nhóm ictal, nền, hỗn hợp. Đoạn đích 16 giây, bước suy luận 2 giây, trung bình dự đoán chồng lấn, ngưỡng 0,85.

Trên TUSZ, Event-F1 là 64,4% khi không thêm ngữ cảnh, 69,5% khi thêm 64 giây quá khứ và 72,1% khi thêm 32 giây mỗi phía. Cấu hình đối xứng phải đợi thêm 32 giây dữ liệu tương lai. Đây là chi phí nhìn trước, khác độ trễ tính từ lúc bắt đầu cơn. Với nhóm, cần so V1 với Mean5 cùng độ dài đầu vào, rồi kiểm tra độ trễ do làm trơn và yêu cầu duy trì cảnh báo.

## 4. Helsinki: cùng bộ dữ liệu, khác định nghĩa nhãn

### 4.1. Stevenson và cộng sự, CNN + SVM + OUT, EMBC 2019

[Bản toàn văn tại Aalto](https://aaltodoc.aalto.fi/server/api/core/bitstreams/df02d21a-465a-4c81-bbf8-f47a21bdcd39/content), mục II–IV, Bảng I.

LOPO trên Helsinki 79 trẻ, tối ưu SVM bằng năm fold bên trong. EEG 18 kênh, 64 Hz, đoạn 16 giây dịch 4 giây. CNN 11 lớp tích chập kết hợp 22 đặc trưng thủ công, SVM-RBF và phát hiện ngoại lệ. Dùng trung bình trượt, cực đại qua kênh, lọc trung vị và mở rộng cảnh báo. Loại thời gian bất đồng khi đánh giá. AUC gộp 0,952, độ nhạy cơn 71%, 1,0 phát hiện sai/giờ. AUC trung vị 0,977 chỉ tính trên 39 trẻ có cơn. Không dùng số 39 này thay cho số ca đủ điều kiện PS trong repo.

### 4.2. Hogan và cộng sự, ConvNeXt, 2025

[npj Digital Medicine](https://www.nature.com/articles/s41746-024-01416-x), Methods, [Bảng 2](https://www.nature.com/articles/s41746-024-01416-x/tables/2), [Bảng 3](https://www.nature.com/articles/s41746-024-01416-x/tables/3).

Phát triển trên 202 trẻ tại Cork, chia 80:20 theo trẻ rồi học lại trên toàn bộ Cork. Helsinki 79 trẻ là test ngoài trung tâm với đồng thuận 3/3. ConvNeXt XL khoảng 21 triệu tham số, xử lý từng kênh ở 64 Hz. Đoạn 16 giây, bước train 4 giây và test 0,25 giây. Lấy cực đại qua kênh, làm trơn 32 giây, ngưỡng 0,5, xử lý các đoạn và khoảng trống dưới 10 giây.

AUC gộp 0,982, độ nhạy theo thời gian 72,9%, 0,459 phát hiện sai/giờ. Nhóm dùng đa số 2/3 và huấn luyện riêng trong Helsinki. Khi kiểm tra tác động của quy tắc nhãn, có thể chấm lại trên các giây đồng thuận, nhưng cách đó không biến thí nghiệm thành kiểm thử ngoài trung tâm.

## 5. Quyết định cho bài của nhóm

**Câu hỏi có thể kiểm chứng:** với cùng lượng nhãn nguồn và cùng EEG đích, thay phép lấy trung bình điện cực bằng phép chiếu học được có giúp phát hiện thêm cơn ở mức báo giả chấp nhận được không? Tác dụng đó còn giữ khi thêm ngữ cảnh quá khứ 5 giây không? Mười bài trên cho thấy đa thang, attention và CP đều đã có tiền lệ.

| Biến thể | Chiếu sau trung bình | Chiếu theo dải và kênh |
|---|---|---|
| DTDGC 1 giây | A: DTDGC | B: Channel Conv |
| V1 5 giây | C: V1 Full | D: V1 + Channel Conv |

1. So B với A và D với C để đo tác dụng đổi phép chiếu. Tương tác là `(D − C) − (B − A)`, tính trên cùng thước đo, người và seed. V1 đổi cả khối đầu và đầu ra thời gian. Mean5 giúp kiểm tra lợi ích của ngữ cảnh đơn giản. Muốn tách riêng hai khối cần thêm lượt chỉ đổi một khối.
2. Phép chiếu mới cũng giảm mạnh số tham số. Để phân biệt tác dụng giữ thông tin từng kênh với tác dụng giảm tham số, thêm đối chứng lấy trung bình điện cực rồi chiếu hẹp với số tham số gần tương đương. Với baseline ngoài, ưu tiên EEGNet, DeepConvNet, TCN và một bản có cùng 5 giây lịch sử nếu triển khai được.
3. Hiện nhóm hiệu chỉnh hậu nghiệm trên kết quả test của những người khác. Mô hình tạo các kết quả đó có thể đã học từ người đích. Đề xuất dành riêng người nguồn cho validation trong từng fold để chọn ngưỡng và luật báo động. So quy tắc duy trì liên tiếp với quy tắc bỏ phiếu kiểu Lian trên **cùng thời lượng**. Bốn phiếu trong sáu cửa sổ 2 giây không tương đương bốn trong sáu cửa sổ 1 giây.
4. Báo số cơn phát hiện, FA/h thực tế, độ trễ, cơn ngắn và số người bỏ sót toàn bộ cơn. Chấm bổ sung với dung sai 0 giây bên cạnh ±30 giây. Nếu lợi ích mất khi bỏ dung sai, cần xem lại thời điểm bắt đầu báo động. [Event-F1 trong repo](../02-benchmark/hieu-chinh-nguong-fa.md) dùng luật riêng, chưa đối chiếu với [SzCORE](https://pmc.ncbi.nlm.nih.gov/articles/PMC12489712/) chính thức.
5. Để kiểm tra giới hạn do dữ liệu nguồn, so lấy từ một cơn với nhiều cơn, giữ cùng số mốc nhãn mỗi người, cache riêng và cùng vùng test. Tách thay đổi này khỏi thí nghiệm tăng tổng số nhãn. Không suy ra nguyên nhân hiệu năng thấp chỉ từ chênh lệch với bài khác.

Khi viết bài, dùng các số công bố trong phần nghiên cứu liên quan, kèm cách chia và đơn vị đo. Dùng [bảng của nhóm](../99-luu-tru/tien-do-cp-2026-12-20.md) cho các so sánh thực nghiệm. Hiện dữ liệu ủng hộ kết luận giảm tham số. Còn thiếu kết quả đủ ca và nhiều seed để kết luận về độ nhạy CP của cấu hình kết hợp.
