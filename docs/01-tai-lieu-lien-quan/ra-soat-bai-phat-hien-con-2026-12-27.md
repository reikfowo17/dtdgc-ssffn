# Rà soát bài về phát hiện cơn, 2025–2026

27/12/2026. Bổ sung cho [foundation model](../06-thu-nghiem-chung/thu-nghiem-foundation-model-2026-12-26.md) và [thiết kế cải tiến](../04-lite/thiet-ke-cai-tien-kien-truc-2026-12-26.md). Ưu tiên bài có thử trên **người mới** hoặc có bảng tháo khối.

Cột "Đọc" cho biết mức chắc chắn: **T** = đọc được toàn văn phần cần; **M** = một phần lấy qua bản trích tự động, phải đối chiếu bảng gốc trước khi trích vào bài; **A** = chỉ tóm tắt hoặc đoạn trích tìm kiếm.

## 1. Kết luận

1. **Khi chia theo người và chấm trên EEG liên tục, chưa bài nào giải xong CHB-MIT.** Các con số 97–99% đều đến từ chia ngẫu nhiên, cửa sổ đã cân bằng, hoặc bỏ bớt người.
2. **Đồ thị chưa có bằng chứng vững.** Bài có kiểm định (EPI-SPA Net) thấy bỏ đồ thị bắt được nhiều cơn hơn. Bài báo cáo đồ thị giúp mạnh (CG-MambaNet) không khớp ngưỡng khi so báo giả, và trên Siena thì AUROC giảm khi thêm đồ thị.
3. **Ngữ cảnh thời gian là phần có bằng chứng tốt nhất**, nhưng lợi ích bão hòa, và thử A của ta cho thấy một phần lớn chỉ là làm mượt.
4. **Phổ và tín hiệu thô bổ sung cho nhau, mức lợi nhỏ** (khoảng 2 điểm AUROC ở bài đo rõ nhất).
5. **Rất ít bài tháo khối đúng cách.** Đa số chỉ một seed, không kiểm định, so báo giả ở ngưỡng khác nhau. Đây là chỗ bài của ta có thể đứng.

## 2. Các bài thử trên người mới

| Bài | Nơi đăng | Kiến trúc | Cách đánh giá | Kết quả chính | Đọc |
|---|---|---|---|---|---|
| [EPI-SPA Net](https://www.frontiersin.org/journals/artificial-intelligence/articles/10.3389/frai.2026.1962680/full) | Frontiers in AI 2026 | Wavelet thực nghiệm + siêu đồ thị + capsule, tầng thời gian thứ hai | CHB-MIT, bỏ từng người (23), ngưỡng từ 2 người validation, 1 seed | 52,4% cơn, trung vị 0,70 báo giả/giờ, AUROC 0,886 | M |
| [CG-MambaNet](https://arxiv.org/html/2606.08226v1) | arXiv 2026, bài **dự báo** cơn | CNN + GCN + Mamba + BiLSTM | CHB-MIT 22 người, Siena 6 người, bỏ từng người, 5 seed | AUROC 0,815 và 0,710 | M |
| [Chung và cộng sự](https://pmc.ncbi.nlm.nih.gov/articles/PMC13434507/) | Clin Exp Pediatr 2026 | CNN hai nhánh trên **từng kênh**, cửa sổ 2 giây, báo động nếu một kênh bất kỳ dương | Bỏ từng người, bỏ người có cơn trung bình dưới 30 giây; có bệnh viện ngoài | CHB-MIT 80,1% ở 1,13 báo giả/giờ; bệnh viện ngoài 25/25 cơn ở 0,38–0,67 | M |
| [Cổng bất thường LOF](https://www.mdpi.com/1424-8220/26/22/7128) | Sensors 2026 | Đặc trưng phổ tương đối + LOF, không mạng sâu | CHB-MIT bỏ từng người, gộp chb01 với chb21 | Độ nhạy cơn 0,97 ở 1,5 báo giả/giờ (số lạc quan, cần kiểm tra cách chọn siêu tham số) | M |
| [Đặc trưng đa miền](https://www.mdpi.com/2306-5354/13/12/1515) | Bioengineering 2026 | 37 đặc trưng, **một kênh**, LightGBM/ANN/SNN | 24 ca, 6.939 cửa sổ chọn sẵn | AUROC 0,835; báo giả 24,5/giờ | M |
| [ECNorm](https://escholarship.org/uc/item/6mt485x8) | CogSci 2025 | Chuẩn hóa từng kênh + 2 lớp LSTM | CHB-MIT 22 người, cửa sổ 1 giây đã cân bằng, bỏ chb12 | AUROC 81,9 (1 giây), 82,8 (100 giây) | T |
| [ConvNeXt–BiLSTM](https://arxiv.org/html/2609.22141) | arXiv 2026 | Ảnh wavelet vào ConvNeXt đã tiền huấn luyện + BiLSTM, 28,3 triệu tham số | 14/24 ca, bỏ từng ca, đo theo đoạn | Độ chính xác 97,5%; không có báo giả/giờ, không nói ngưỡng chọn ở đâu | T |
| [LookAroundNet](https://arxiv.org/html/2601.06016) | arXiv 2026 | Transformer theo kênh rồi qua kênh, 16 giây + 32 giây trước và **sau**, 0,5 triệu tham số | TUSZ, Siena, SeizeIT1, chuẩn SzCORE | Siena: 69,1% ở 3,2 báo giả/ngày | M |
| [SeizureTransformer](https://arxiv.org/html/2504.00336) | arXiv 2025, nhất cuộc thi SzCORE | U-Net + Transformer, 60 giây, điểm cho từng mẫu | TUSZ; cuộc thi trên dữ liệu kín | F1 cơn 0,671 trên TUSZ | M |
| [Cuộc thi SzCORE](https://arxiv.org/html/2505.18191) | arXiv 2025–2026 | 28 thuật toán | 65 người, 4.360 giờ, dữ liệu kín | F1 cao nhất 32%, độ nhạy 37%; 7 kiến trúc đứng đầu không khác nhau có ý nghĩa | M |
| [HyBrain](https://arxiv.org/html/2609.37730v1) | arXiv 2026 | Phổ + Mamba theo kênh + nhóm mềm kênh–thời gian | Theo cách chia của EvoBrain | CHB-MIT 12 giây: AUROC 0,924 | M |
| [EvoBrain](https://arxiv.org/html/2509.15857) | NeurIPS 2025 (theo kho mã) | Hai dòng Mamba + GCN, đồ thị thay đổi theo thời gian | CHB-MIT: 15% **dữ liệu của từng người** để test | AUROC 0,94, không phải người mới | M |
| [MOSAIC](https://arxiv.org/html/2611.09496) | arXiv 2026, điện não trong sọ | CNN theo kênh + đồ thị học được | Bỏ từng người, 5 seed | κ 51,1 | T |
| [CNN–BiLSTM đối kháng](https://arxiv.org/html/2505.15203) | arXiv 2025 | CNN 1 giây, BiLSTM trên cả bản ghi, khử thông tin người bệnh | 20 người, mỗi người 1 cơn, bỏ từng người, 15 seed | AUROC: CNN 0,81; thêm BiLSTM 0,92; thêm đối kháng gần như không đổi (0,923) | T |
| [RobustSeiz](https://arxiv.org/html/2609.04007) | Comput. Methods Programs Biomed. 2026 (theo trang bài) | Kiểm tra 4 mạng có sẵn | EEGNet học trên TUSZ, thử thẳng trên CHB-MIT, chuẩn SzCORE | EEGNet trên CHB-MIT: độ nhạy 0,76, 74 báo giả/ngày, độ chính xác báo động 0,05 | T |
| [PySeizure](https://arxiv.org/html/2508.07253v1) | arXiv 2025 | 7 mô hình và ghép phiếu, cửa sổ 1 giây | Chia 3 phần theo người, chỉ đo theo cửa sổ | CHB-MIT AUROC 0,904; đổi bộ dữ liệu còn khoảng 0,62–0,64 (tóm tắt của bài ghi 0,762, không khớp bảng) | T |

Bài chia ngẫu nhiên theo cửa sổ, **không dùng để so sánh:** [ConvMambaNet](https://arxiv.org/html/2601.13234) (99%), [INT8/SNN](https://arxiv.org/html/2607.16296) (AUROC 0,96), [bài gộp EEG và iEEG](https://arxiv.org/html/2610.16596) (98,6%).

## 3. Các bảng tháo khối đáng chú ý

**EPI-SPA Net, CHB-MIT, 185 cơn** (M). Bài tự báo cáo mọi p đã hiệu chỉnh đều từ 0,39 trở lên.

| Bản | Cơn bắt được | Báo giả/giờ, gộp | AUROC |
|---|---:|---:|---:|
| Đầy đủ | 97 | 6,51 | 0,886 |
| Bỏ đồ thị | 105 | 4,77 | 0,879 |
| Đồ thị thường | 96 | 5,17 | 0,892 |
| Bỏ wavelet | 103 | 6,00 | 0,906 |
| EEGNet | 84 | 5,84 | 0,867 |

**CG-MambaNet** (M). Thêm GCN: AUROC CHB-MIT 0,773 → 0,815 và báo giả 1,67 → 0,32, nhưng Siena 0,722 → 0,710. Ngưỡng chọn riêng cho từng bản nên mức giảm báo giả không so ngang được.

**MOSAIC** (T). Đồ thị học được hơn ma trận đều 2,3–3,7 điểm κ. Không có bản bỏ hẳn đồ thị. Bỏ khối thời gian mất 20–33 điểm κ.

**[EEG ít kênh](https://arxiv.org/html/2606.11970)** (TUSZ, T). AUROC: chỉ thời gian 83,5; chỉ phổ 84,1; gộp 85,9.

**LookAroundNet** (M). F1 trên TUSZ: không ngữ cảnh 64,4; thêm 64 giây mỗi bên 73,8. Ghép nhiều mạng lợi hơn kéo dài ngữ cảnh.

**[Channel Reflection](https://arxiv.org/html/2412.03224)** (M). Lật trái–phải khi huấn luyện, người mới, hai bộ dữ liệu động kinh: EEGNet tăng 0,8–0,9 điểm, EEGWaveNet tăng 1,4–3,2 điểm.

## 4. Điều rút ra cho kiến trúc của ta

| Ý của paper gốc | Bằng chứng ngoài | Hướng xử lý |
|---|---|---|
| Hai nhánh thô và phổ | Bổ sung nhau, lợi nhỏ | Giữ, làm gọn |
| Wavelet | Bỏ đi không kém (EPI-SPA) | So với dải tần đơn giản |
| Đồ thị | Yếu, trái chiều | Thử bỏ; thử dùng hình học qua đối xứng trái–phải |
| Cross-attention | Không tìm được đối chứng sạch cho phát hiện cơn | So với phép nối |
| Cửa sổ 1 giây | Các bài đứng đầu dùng 12–60 giây | Thử ngữ cảnh quá khứ, luôn kèm bản chỉ làm mượt |

Ý lật trái–phải và chuẩn hóa theo kênh đều đã có người làm, nên không được gọi là đóng góp mới.

## 5. Chưa đọc được

ScienceDirect, World Scientific và trang của Đại học Okayama từ chối truy cập tự động; Springer và Nature báo lỗi máy chủ; PubMed, PMC và OpenReview chặn bằng bước kiểm tra trình duyệt ở vài bài. Tôi không tìm cách vượt qua. Nên tải tay các bài sau rồi để vào `docs`:

- [Dual-branch channel attention](https://link.springer.com/article/10.1007/s00521-026-12518-w), Neural Computing and Applications 2026. Gần kiến trúc của ta nhất.
- [SE-TCN-MGRU](https://link.springer.com/content/pdf/10.1007/s10791-026-10594-z.pdf), Discover Computing 2026. Bỏ từng người trên đủ 24 ca.
- [Sinh–phân biệt kết hợp](https://www.nature.com/articles/s41598-026-55673-9), Scientific Reports 2026. Bỏ từng người, báo cáo 4,7 báo giả/giờ (A).
- [Thích nghi lúc chạy](https://www.worldscientific.com/doi/10.1142/S0129065726500425), Int. J. Neural Systems 2026.
- [Mạng hai nhánh không gian–thời gian](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12200712/) và [GAN theo miền](https://link.springer.com/article/10.1007/s13755-025-00366-2), 2025.
- [FPMBGCN](https://www.sciencedirect.com/science/article/abs/pii/S1746809426004581), Biomedical Signal Processing and Control 2026.
- [Huấn luyện đối kháng theo trạng thái](https://okayama.elsevierpure.com/en/publications/eeg-based-cross-patient-epileptic-seizure-detection-via-state-con/), IEEE Access 2026.

## 6. Tìm thêm bằng AnySearch: khối nền có mới không (27/12, buổi chiều)

Khoảng 20 lượt tìm, sau đó hết hạn mức miễn phí. Không tìm thấy bài làm đúng tổ hợp của ta; điều đó không chứng minh là không có.

**Bài có cùng ý so với nền của bệnh nhân**

| Bài | Làm gì | Khác ta | Đọc |
|---|---|---|---|
| [AM-FBC](https://cris.maastrichtuniversity.nl/en/publications/adaptive-median-feature-baseline-correction-for-improving-recogni), Neurocomputing 2020 | Hiệu chỉnh nền của đặc trưng bằng trung vị thích nghi, SVM, bỏ từng người, 40 bệnh nhân hồi sức; bài kết luận bước này làm tăng kết quả | Hai đặc trưng thủ công, không mạng sâu | A |
| [NDD](https://www.medrxiv.org/content/10.64898/2026.02.15.26346325v1.full-text), medRxiv 2026 | Đo độ lệch so với nền của từng bệnh nhân, từng kênh, không cần nhãn; EEG da đầu hồi sức: học nền từ 20 phút đầu, 50 bệnh nhân, AUROC 0,77 | Mô hình tự hồi quy, nền cố định, không có bộ phân loại học từ người khác | T, một phần |
| [TRACE](https://openreview.net/forum?id=rRMp37rQFw), OpenReview 2026 | So từng đoạn SEEG với nền của chính nó để tìm lúc khởi phát | Điện cực trong sọ, định vị khởi phát | A (trang chặn truy cập tự động) |

**Bài mới có báo giả/giờ trên người mới, CHB-MIT**

| Bài | Kết quả | Điểm phải lưu ý | Đọc |
|---|---|---|---|
| [Kartali và cộng sự](https://lrss.fri.uni-lj.si/Veljko/docs/Kartali2026EEG.pdf), IcETRAN 2026 | TCN nhân quả 1 giây; bảng theo người: độ nhạy trung bình 72,0% ở 0,62 báo giả/giờ; bản ưu tiên độ nhạy 78,0% ở 1,59 | Ngưỡng chỉnh riêng cho từng người test; bỏ chb06; phần kết luận ghi 78,0% kèm 0,62, không khớp phần kết quả | T |
| [Pedram và cộng sự](https://www.sciencedirect.com/science/article/pii/S2590123026042702), Results in Engineering 2026 | TCN; 91,0% cơn ở 3,21 báo giả/giờ; AUROC 0,866 theo cửa sổ | Bỏ từng ca, chb01 và chb21 cùng một người nhưng tính là hai ca | A |
| [Ali và cộng sự](https://pmc.ncbi.nlm.nih.gov/articles/PMC11286169/), 2024 | Rừng ngẫu nhiên; 75,3% cơn, bỏ từng ca | Kartali dẫn lại mức 5,32 báo giả/giờ | T, một phần |
| [Rehman và cộng sự](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899994/), Sensors 2026 | 95% độ nhạy, không báo giả trong 24 giờ | Chỉ 6 bệnh nhân | T, một phần |

[Hybrid Ensemble](https://arxiv.org/html/2609.35876v1) (74,2% ở 1,24 báo giả/giờ) là bài **dự báo** cơn, không so với ta. Ghosh 2026 và Farooq 2026 vẫn chưa đọc được (máy chủ báo lỗi 503).

## 7. Kiểm lại kỹ hơn (27/12, tối)

### 7.1. Khối nền cũ hơn ta đã ghi

| Bài | Làm gì | Đọc |
|---|---|---|
| [Logesparan 2015](https://link.springer.com/article/10.1007/s11517-015-1303-x) (MDM) | Chuẩn hóa đặc trưng bằng trung vị trượt có quên dần; tốt nhất trong năm cách của bài | Qua Bogaarts 2016 |
| [Bogaarts 2016](https://link.springer.com/article/10.1007/s11517-016-1479-8) | Lấy đặc trưng (có công suất dải tần) trừ nền trượt của chính bệnh nhân, từng kênh, rồi đưa vào SVM học từ người khác; 17 bệnh nhân hồi sức, 4.018 giờ | Toàn văn |

- Phần lõi "công suất dải tần trừ nền trượt của bệnh nhân, bộ phân loại học từ người khác" đã có từ 2016. **Không được viết đây là ý mới.**
- Trong bài Bogaarts, MDM không hơn nền cố định (p = 0,27). Loại đoạn bất thường khỏi nền thì hơn cả nền cố định (p = 0,015) lẫn MDM (p = 0,0065). Bài cần chuyên gia chọn 3 phút nền đầu; khối của ta không cần. Khối của ta cũng chưa loại đoạn bất thường khỏi nền.
- Chưa tìm thấy bài đặt khối này lên nhiều mạng sâu và đo ở cùng mức báo giả/giờ trên người mới. Đó là phần còn có thể nhận, với điều kiện có thêm một bộ dữ liệu.
- [Deo 2026](https://jidmis.org/index.php/jidmis/article/download/2901/1230/5780) (Cross-Patient Memory Fusion) không trùng: bộ nhớ chứa mẫu có nhãn của bệnh nhân train, không phải nền của người đang đo.

### 7.2. Số của ta: hai cách tính trung bình

CP, 23 người, 174 cơn, 689 giờ (chỉ phần sau cơn đầu của mỗi ca), 3 seed, mức đặt 1 báo giả/giờ.

| Mạng | Trung bình theo người | Gộp mọi cơn | Báo giả/giờ |
|---|---|---|---|
| Mạng mới | 78,2 | 67,4 | 0,98 |
| EEGNet + khối nền | 78,5 | 67,6 | 1,03 |
| EEGNet | 73,4 | 51,0 | 1,01 |

Bỏ dung sai ±30 giây quanh cơn (điểm đã lưu, chọn lại ngưỡng, không train lại):

| Mạng | Trung bình theo người | Gộp mọi cơn | Báo giả/giờ | S |
|---|---|---|---|---|
| Mạng mới | 73,0 | 58,6 | 1,00 | 73,5 |
| EEGNet + khối nền | 75,4 | 63,8 | 1,05 | 74,6 |
| EEGNet | 69,3 | 43,7 | 1,05 | 70,3 |

Chênh lệch S khi bỏ dung sai: mạng mới − EEGNet +3,2 [−3,0; 9,4]; mạng mới − EEGNet có khối nền −1,2 [−3,9; 1,5]. Kết luận không đổi. Số: `results/spectral/block_study/round5_lopo_collar0/`. Chấm lại với dung sai 30 giây cho đúng kết quả đã lưu (mạng mới, seed 7).

### 7.3. Đối chiếu với bài khác theo cùng cách tính

Vẫn chỉ là đối chiếu trên giấy: phần test, nhãn dùng để học và luật khớp cơn khác nhau.

| Bài | Kết quả của bài | Ta, tính gần giống nhất |
|---|---|---|
| Chung 2026 | Gộp cơn 80,1% (113/141) ở 1,13; bỏ chb06, chb14, chb16, chb24; ngưỡng chỉnh riêng từng người (phụ lục), nên số này lạc quan | Gộp cơn 77,1% ở 1,10 (mạng mới); 77,1% ở 1,16 (EEGNet + khối nền) |
| EPI-SPA Net 2026 | Gộp cơn 52,4% (97/185) ở 6,51 báo giả/giờ gộp; theo người 71,9%, trung vị 0,70 báo giả/giờ; không dung sai | Không dung sai: gộp cơn 58,6% ở 1,00; theo người 73,0% |
| Kartali 2026 | Theo người 72,0% ở 0,62; ngưỡng chỉnh theo từng người test; bỏ chb06 | Bỏ chb06: 72,6% ở 0,55; 81,7% ở 1,06, ngưỡng lấy từ người khác |

**Bài không nên đem số ra so:**

- [Cổng LOF, Sensors 2026](https://www.mdpi.com/1424-8220/26/22/7128): tiêu đề ghi 1,5 báo giả/giờ, nhưng bảng theo người nằm trong khoảng 1,5–2,6, trung bình khoảng 2,0. Tham số α có thể đã chọn theo kết quả test. Phần này đọc qua bản tóm tắt.
- [Mô hình lai sinh–phân biệt 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13530247/): 4,72 báo giả/giờ, độ nhạy theo cửa sổ 55,1%. Bài coi 18/24 ca là không có cơn, trong khi mọi ca CHB-MIT đều có cơn.
- [LOSO đa miền, Bioengineering 2026](https://www.mdpi.com/2306-5354/13/12/1515): một kênh, 6.939 cửa sổ chọn ra; 45,9% ở 24,5 báo giả/giờ.
- Pedram 2026: trang chặn truy cập, vẫn chỉ có tóm tắt.

### 7.4. Hai mô hình mới có thể chạy trong benchmark

Chỉ đọc mã, chưa chạy.

| | [SeizureTransformer](https://arxiv.org/abs/2504.00336) | [EvoBrain](https://arxiv.org/abs/2509.15857) |
|---|---|---|
| Đầu vào | 60 giây, 256 Hz, 18–19 kênh | 12 giây, 200 Hz, 19 kênh, phổ từng giây |
| Tham số | 37,8 triệu (tính từ kích thước lớp; 3,2 triệu trong đó không dùng) | 0,11 hoặc 0,18 triệu (bài ghi hai số) |
| Nhãn | Từng mẫu tín hiệu | Cả đoạn 12 giây |
| Nhìn tương lai | Có: chú ý hai chiều trong 60 giây, chuẩn hóa theo cả bản ghi | Không, nếu lấy đoạn kết thúc ở giây hiện tại |
| CHB-MIT trong bài | Không | AUROC 0,94, chọn ngẫu nhiên 15% dữ liệu để test, không có báo giả/giờ |
| Vướng khi chạy | Cần đoạn dài có nhãn liên tục; vượt mức 128 giây nền + 128 giây cơn của ta nếu không che nhãn | Cần `mamba-ssm`, tức phải có Linux và CUDA |

- **Nên chạy EvoBrain trước:** nhỏ, có đồ thị động thật (DTDGC tuy tên là "dynamic" nhưng hai ma trận kề là cố định), và không phải đổi giao thức.
- **Phải xử lý trước:** `create_edge_tuples_and_features` đổi trục lô và trục thời gian bằng `reshape` thay vì hoán vị. Với lô lớn hơn 1, cạnh đồ thị của một mẫu bị lẫn từ mẫu khác. Nên chạy cả bản gốc lẫn bản sửa và nên hỏi tác giả.
- SeizureTransformer chỉ nên báo như một mốc "được nhìn trước tới 60 giây", tách khỏi các mạng nhân quả.

## 8. Đồ thị động và transformer (28/12)

**Đồ thị của paper gốc là đồ thị tĩnh.** Hai ma trận kề ngang và dọc dựng một lần từ montage. Ta mới thử bỏ hoặc thêm đồ thị tĩnh, **chưa thử đồ thị động**, nên không được viết là đồ thị động không có ích.

| Bài phổ + đồ thị | Đặc trưng | Cách dựng cạnh | Phép tháo khối | Hạn chế |
|---|---|---|---|---|
| [DCRNN](https://arxiv.org/abs/2104.08336) | Log-FFT từng giây | Khoảng cách, hoặc tương quan trong đoạn | Không tiền huấn luyện: 0,812–0,824, CNN 0,812 (TUSZ, 12 giây) | Cửa sổ |
| [EvoBrain](https://arxiv.org/html/2509.15857v2) | Log STFT | Tương quan, mỗi thời điểm một đồ thị | Động hơn tĩnh, bỏ GCN thì giảm; bài chỉ có hình, không có số | CHB-MIT không tách người |
| [IRENE](https://arxiv.org/html/2604.01595) | Miền tần số | Học được, thưa, trơn theo thời gian | AUROC 0,916 → 0,884 khi bỏ đồ thị học được (TUSZ, 60 giây) | Không ghi rõ cách tách người; không có báo giả/giờ |
| [HyBrain](https://arxiv.org/html/2609.37730v1) | Log STFT | Nhóm mềm học được thay cho cạnh | Bỏ khối: 0,899 → 0,888 (12 giây), 0,908 → 0,866 (60 giây) | Theo cách chia của EvoBrain |
| [MOSAIC](https://arxiv.org/html/2611.09496) | iEEG | Học được, có tự chưng cất | κ: đồ thị đều 48,8; học được 48,3; học được có ổn định hóa 51,1 | iEEG, bỏ từng người ra |

| Bằng chứng về transformer | Kết quả |
|---|---|
| [EEG-FM-Compass](https://arxiv.org/html/2612.20103), CHB-MIT, bỏ từng ca | ShallowConv 80,2; Deformer 79,8; Conformer 78,6; EEGNet 77,4; CNN-T 76,3. Không có kiểm định |
| [Khóa luận UAB](https://ddd.uab.cat/record/337356), CHB-MIT, 5 nhóm theo ca | Chú ý giữa các kênh thay cho nối thẳng, sau CNN: F1 46,6 → 60,5, độ nhạy 53,9 → 78,9, độ đặc hiệu 91,3 → 88,8. Độ lệch giữa các nhóm tới 18,9 điểm F1; không có báo giả/giờ |
| [LookAroundNet](https://arxiv.org/html/2601.06016) | 0,5 triệu tham số, train trên 579 + 254 người, dùng cả tương lai. Không có bản bỏ transformer |
| [Large EEG-U-Transformer](https://arxiv.org/html/2504.00336v3) | Chỉ thêm transformer: tăng ít và dao động lớn hơn; cần đi cùng CNN |

**Nhận định.** Chú ý giữa các kênh chính là một đồ thị động đầy đủ, nên một phép thử nhỏ trả lời được cả hai câu hỏi: giữ nguyên phổ + nền, chỉ đổi cách trộn 18 kênh (nối thẳng, đồ thị đều, đồ thị montage, đồ thị tương quan động, chú ý một lớp). Transformer lớn theo thời gian chưa hợp với mức nhãn 128 + 128 giây mỗi ca. Chưa chạy.

Không đọc được: Graph Transformer with Dynamic Learning (PubMed 43231833, trang chặn).

## 9. Nền bệnh nhân, thích nghi lúc chạy và Helsinki (28/12, đêm)

### 9.1. Khối nền: ai đã làm gì

| Bài | Dữ liệu | Kết quả | Ý nghĩa với ta |
|---|---|---|---|
| [Bogaarts 2016, nền có lọc](https://link.springer.com/article/10.1007/s11517-016-1479-8) (đọc toàn văn) | 17 người hồi sức có cơn, 4.018 giờ tính cả 53 bản ghi, SVM học từ trẻ sơ sinh | Nền trượt so với nền cố định: p = 0,27. Nền có lọc so với nền trượt: p = 0,0065; so với nền cố định: p = 0,015 | Khối nền là ý có trước. Đoạn lạ lọt vào nền làm hỏng nền |
| [Bogaarts 2014](https://aesnet.org/abstractslisting/seizure-detection-in-adults-using-feature-baseline-correction-on-a-neonatal-eeg-trained-classifier) (tóm tắt hội nghị) | 57 trẻ sơ sinh, 21 người lớn, bỏ từng người ra | Có hiệu chỉnh nền: AUC 0,81 → 0,91 ở trẻ, 0,87 → 0,95 ở người lớn. Khoảng 80% cơn ở trẻ với khoảng 1,5 báo giả/giờ | Cơ sở để mong khối nền có ích trên Helsinki |
| [Cổng LOF 2026](https://www.mdpi.com/1424-8220/26/22/7128) | CHB-MIT, bỏ từng người | Chuẩn hóa chỉ bằng thống kê của người train | Không dùng nền của người mới |

**Không được viết khối nền là ý mới.** Phần còn có thể là đóng góp: dùng nhân quả, không cần chuyên gia chọn đoạn sạch, gắn được vào mạng sâu, đo bằng báo giả/giờ trên người mới, và có phép tháo khối.

### 9.2. Sửa mô hình lúc chạy thì sao

[NeuroAdapt-Bench 2026](https://arxiv.org/html/2604.16926v3) thử Tent, SHOT và T3A trên bốn mô hình nền, năm bộ dữ liệu. Trong 145 so sánh có ý nghĩa thống kê, 17 tăng và 128 giảm. Trên CHB-MIT, T3A tăng độ chính xác cân bằng nhưng không tăng AUROC; Tent và SHOT phần lớn làm giảm AUROC. Số riêng cho CHB-MIT lấy qua bản tóm tắt phụ lục, phải đối chiếu lại trước khi trích.

### 9.3. Độ bền khi điều kiện ghi thay đổi

[RobustSeiz 2026](https://arxiv.org/pdf/2609.04007) (đọc trang 1–9) thử 36 kiểu nhiễu trên 4 bộ phát hiện:

- EEGNet học trên TUSZ, đem sang CHB-MIT: độ nhạy 0,76 nhưng 73,8 báo giả mỗi 24 giờ, F1 theo cơn 0,09.
- EEGNet (1.649 tham số) chỉ kém SeizureTransformer (44,1 triệu) 0,05 F1 trên TUSZ.
- Nhiễu tiếp xúc điện cực 200 µV: độ nhạy EEGNet 0,58 → 0,03, SeizureTransformer 0,57 → 0,06, báo giả cũng giảm nên không ai biết máy đã hỏng. Nguyên nhân các tác giả nêu: hai mạng này chia cho độ lệch chuẩn của cả bản ghi, nhiễu làm số chia phình lên.
- Độ chính xác khi sạch không dự đoán được độ bền.

### 9.4. Helsinki

| Bài | Cách chia | Kết quả |
|---|---|---|
| [WDB-CNN, 12/2026](https://www.mdpi.com/1424-8220/26/24/7886), 9.574 tham số, 58/79 trẻ | Trộn cửa sổ trong từng trẻ | AUC 0,914 |
| Cùng bài, cùng mạng | Bỏ từng trẻ ra | AUC 0,775; độ nhạy theo cơn 65,2% ở 7,1 báo giả/giờ sau khi gộp |
| [U-NeXt, 10/2026](https://arxiv.org/html/2610.32811), khoảng 21,7 triệu tham số | Học từ 202–278 trẻ khác (6.487–10.893 giờ), Helsinki chỉ để test | AUC 0,991–0,992; 72–76% cơn ở 0,23–0,27 báo giả/giờ |
| [SVM Helsinki](https://ar5iv.labs.arxiv.org/html/2202.12023) | 10 nhóm trẻ | AUC trung vị theo trẻ 0,992 |

- WDB-CNN là **bằng chứng độc lập cho luận điểm chính của bài ta**: cùng mạng, cùng dữ liệu, đổi cách chia thì AUC giảm 0,14. Nên trích.
- AUROC người mới của ta trên Helsinki (khoảng 0,66–0,70) **thấp hơn nhiều** SVM dùng đủ nhãn. Ta chỉ dùng tối đa 128 giây mỗi lớp mỗi trẻ, cửa sổ 1 giây và nhãn 2/3 chuyên gia, trong khi SVM dùng cửa sổ 16 giây. Phản biện sẽ hỏi điểm này, cần nói rõ trong bài rằng mức nhãn bị giới hạn.

### 9.5. PSD-LW-DCN, bài gần mạng phổ của ta nhất

[Gu và cộng sự, Sci Rep 2026](https://doi.org/10.1038/s41598-026-44536-y), đọc phần lớn toàn văn qua Europe PMC (PMC13136392). Năng lượng 5 dải tần trên đoạn 4 giây, mạng tích chập 61.218 tham số, bỏ từng ca ra. CHB-MIT: AUC 0,94, độ nhạy 79,6%, độ đặc hiệu 92,1%, 0,33 báo giả/giờ.

- **Khác ta:** chuẩn hóa bằng thống kê của người train, không có nền của người mới. Mạng của ta nhỏ hơn 6 lần.
- **Không so số được:** đoạn không cơn bị rút từ 77.850 xuống 29.673 cho cân bằng, nên không phải EEG liên tục. Độ đặc hiệu 92,1% trên đoạn 4 giây tương ứng khoảng 70 đoạn báo nhầm mỗi giờ, nên 0,33 báo giả/giờ phải có bước gộp mà phần đọc được không mô tả. Bài cũng không ghi ngưỡng và không nói chb01 với chb21 có cùng nhóm hay không.

Không đọc được toàn văn: [Feng 2026](https://doi.org/10.1142/S0129065726500425), thích nghi lúc chạy; tóm tắt chỉ có số theo đoạn (CHB-MIT 95,2% độ chính xác), không có báo giả/giờ.

## 10. Đọc thêm rạng sáng 28/12: khi nào chuẩn hóa theo nền có hại, và Siena

### 10.1. Chuẩn hóa theo nền

[Logesparan, Rodríguez-Villegas, Casson 2015](https://doi.org/10.1007/s11517-015-1303-x), chỉ đọc được tóm tắt và đoạn trích. Cùng một đặc trưng (độ dài đường), đổi năm cách chuẩn hóa thì AUC lệch tới 52%. Trung vị suy giảm dần tốt nhất; **ba trong năm cách làm kém hơn không chuẩn hóa**. Lý do được nêu: cơn cũng làm số chia tăng, nên giá trị sau chuẩn hóa bị kéo xuống.

- Khớp với ta: khối nền giúp trên CHB-MIT nhưng làm hại mạng phổ trên Helsinki. Chuẩn hóa theo nền có thể hại là điều đã được biết, không phải phát hiện của ta.
- Ngược chiều: [Bogaarts 2014](https://aesnet.org/abstractslisting/seizure-detection-in-adults-using-feature-baseline-correction-on-a-neonatal-eeg-trained-classifier) thấy có ích trên trẻ sơ sinh. Nền của họ lấy từ đoạn không có cơn, còn nền của ta chạy tự động và không biết đâu là cơn.

### 10.2. Chỉ dùng công suất dải tần thì mạnh tới đâu

[Cuộc thi SzCORE 2025](https://arxiv.org/html/2505.18191v1): 65 bệnh nhân, 4.360 giờ, dữ liệu kín. Bộ phát hiện "Band Powers" đạt F1 theo cơn 4, độ nhạy 37% ở 50 báo giả/ngày. Đội thắng (SeizureTransformer) đạt F1 43, độ nhạy 37% ở 1 báo giả/ngày. Gần như mọi đội đạt F1 thấp hơn nhiều so với số tự báo cáo.

- Đây là **bằng chứng ngược** với ý "mạng phổ nhỏ là đủ". Lợi thế của mạng phổ trong thử nghiệm của ta có thể chỉ đúng khi nhãn rất ít.
- Các đội khác nhau về dữ liệu train và hậu xử lý, nên đây không phải phép so có kiểm soát.
- Nên trích để ủng hộ việc đánh giá lại độc lập.

### 10.3. Siena

[MR-EEGWaveNet 2025](https://arxiv.org/pdf/2505.17972) (đọc trang 1–22), 14 người, bỏ từng người, test trên toàn bộ đoạn không chồng:

| Mạng | AUC | F1 theo đoạn | Độ đặc hiệu |
|---|---:|---:|---:|
| EEGWaveNet, 10 giây | 0,919 | 0,161 | 86,0 |
| MR-EEGWaveNet, 10 giây và 2 giây | 0,942 | 0,319 | 93,9 |
| CBraMod đóng băng + LightGBM | 0,876 | 0,120 | 92,8 |

- Mô hình nền tảng đóng băng thua mạng nhỏ train từ đầu, cùng chiều với phép thử của ta ngày 27/12.
- Độ đặc hiệu 93,9% trên đoạn 10 giây vẫn là khoảng 22 đoạn báo nhầm mỗi giờ. Bài không báo số báo giả/giờ theo sự kiện.
- Train bằng mọi cơn của 13 người còn lại, nhiều nhãn hơn ta.

[SzCORE](https://arxiv.org/pdf/2402.13005v2) (đọc trang 1–8) đề nghị ba kiểu đánh giá: riêng từng người theo thời gian, người mới trong một bộ, và người mới giữa các bộ. PS và CP của ta ứng với hai kiểu đầu. Bài khuyên không dùng độ đặc hiệu và độ chính xác làm số chính.

### 10.4. Hai bài đánh giá lại gần ta nhất trong năm 2026

**[Kartali và cộng sự, IcETRAN 6/2026](https://lrss.fri.uni-lj.si/Veljko/docs/Kartali2026EEG.pdf)** (đọc cả 6 trang). CHB-MIT, 18 kênh, cửa sổ 1 giây, TCN nhân quả, 10 nhóm người, test trên EEG liên tục. Rất giống nhánh CP của ta.

| Cách đặt ngưỡng | Độ nhạy theo cơn | Báo giả/giờ |
|---|---:|---:|
| Chỉnh riêng cho từng người test | 71,98% | 0,62 |
| Chỉnh riêng, ưu tiên độ nhạy | 78,00% | 1,59 |

- **Ngưỡng được chọn trên chính người test**, và chb06 bị bỏ khỏi trung bình. Ta lấy ngưỡng từ người khác và giữ đủ người, nên điều kiện của ta khó hơn.
- Dù vậy TCN của ta đạt S 73,9 (trung bình ở 0,5, 1 và 2 báo giả/giờ). Hai bên cùng tầm, nên số nền của ta hợp lý so với bài ngoài.
- Bài này train lại một công trình khác trên người mới bằng mã công khai: độ nhạy theo đoạn chỉ còn 23,83%. Đây là thêm một ví dụ độc lập cho luận điểm "số báo cáo giảm mạnh trên người mới".
- **Phải trích và nói rõ khác gì.** Bài đó không có Helsinki, không có khoảng tin cậy theo người, không có nhánh cùng bệnh nhân theo thời gian, không tinh chỉnh.

**[Johny và Sankoorikal, arXiv 11/2026](https://arxiv.org/html/2611.26929)** (đọc phần đầu nguyên văn, phần sau qua bản tóm tắt). Kiểm tra lại mức tăng 36,2 và 29,5 điểm AUROC mà một bài MICCAI 2026 báo cho BIOT và CBraMod trên CHB-MIT. Với trọng số đã train sẵn và bộ dò khớp nhau, mức tăng còn −0,6 (−3,8 đến 2,6) và +0,01.

- Cùng kiểu bài với ta: dựng lại một công trình cụ thể rồi chỉ ra vì sao mức tăng biến mất.
- Cách làm đáng học: khoảng t theo lượt chia, kiểm tra tương đương với biên chọn trước, ghi rõ phân tích nào làm sau khi thấy số. Ta đã dùng cùng các nguyên tắc này.
- Có dùng cả Siena làm bộ thứ hai.

**Hệ quả cho bài của ta.** Không được viết "chưa ai đánh giá lại trên người mới". Phần riêng của ta là: dựng lại đúng DTDGC-SSFFN, đo cả cùng bệnh nhân, người mới và tinh chỉnh, trên hai nhóm tuổi, ngưỡng không chạm người test, khoảng tin cậy theo người.

### 10.5. Đặt ngưỡng cho người mới

[Chatterjee và cộng sự, 4/2026](https://arxiv.org/html/2602.19483), dữ liệu TUEV và TUAB, phân loại đoạn. Khi người hiệu chỉnh khác người test, mọi cách dự đoán bảo giác (conformal) đều không đạt độ phủ mong muốn trên TUEV, và các tác giả coi đây là vấn đề còn mở. Mức cải thiện họ nêu là ở cách chia ngẫu nhiên, không phải theo người. Bài không đo báo giả/giờ. Có thể trích cho ý "ngưỡng khó mang sang người mới"; không tìm thấy bài nào giải được bài toán này trên EEG liên tục.

### 10.6. Vì sao số Helsinki của ta thấp hơn các bài trẻ sơ sinh

**[Hogan và cộng sự, 2024](https://arxiv.org/html/2405.09911v1)** (nửa đầu đọc nguyên văn, phần sau qua bản tóm tắt). Mạng tích chập một kênh, cửa sổ 16 giây, train từ 202 bé ở Cork với nhãn riêng từng kênh, lấy lớn nhất qua các kênh, chấm trên Helsinki.

- AUC gộp 0,982 với bản lớn (20,6 triệu tham số) và 0,980 với bản nhỏ nhất (38,7 nghìn). AUC trung vị trên 39 bé có cơn: 0,996.
- Chỉ chấm các giây cả ba người đọc đồng ý.
- Bảng so sánh của họ còn nêu SVM train ngay trên Helsinki, bỏ từng bé, AUC gộp 0,955. Vậy dữ liệu Helsinki đủ để đạt điểm cao.

**[Kljajic và cộng sự, bản 3/2026](https://arxiv.org/html/2508.04899v2)** (nửa đầu đọc nguyên văn). AUC không đổi khi tỷ lệ nền/cơn tăng, nên che mất báo giả. Họ khuyên báo thêm một số đo cân bằng như MCC, và nêu tỷ lệ dữ liệu bị bỏ khi dùng nhãn đồng thuận. Họ cũng phê bình số báo giả/giờ vì không tính độ dài báo động; phần hạn chế của bài ta nên nhắc điểm này.

**Ta đã kiểm tra gì** (mạng phổ không nền, train đủ nhãn, 3 seed gộp, phần test của ta):

| Cách chấm | AUC gộp | AUC trung vị theo bé |
|---|---:|---:|
| Đa số 2/3, từng giây (cách của ta) | 0,717 | 0,688 |
| Đa số 2/3, trung bình 32 giây | 0,760 | 0,755 |
| Cả ba đồng ý, trung bình 32 giây | **0,796** | **0,817** |

- Nhãn đúng: tính lại từ ba tệp gốc, trùng từng giây với nhãn đã dùng ở cả 79 bé. Điểm khớp tốt nhất ở độ trễ 0 giây.
- Cách chấm giải thích khoảng 0,08. Khoảng còn lại tới 0,96–0,98 nằm ở cách train và mạng, nhiều khả năng là cửa sổ quá ngắn. Đang thử trong `docs/05-mang-pho/thu-nghiem-cua-so-dai-2026-12-28.md`.

**Hệ quả cho bài của ta.** Người phản biện biết mảng sơ sinh sẽ hỏi vì sao AUROC Helsinki chỉ khoảng 0,68. Cần nói rõ: cửa sổ 1 giây theo thiết kế gốc, 128 giây nhãn mỗi lớp, nhãn đa số, AUROC trung bình theo bé, và không so trực tiếp với các bài dùng cửa sổ dài.
