# Đối chiếu kiến trúc, cách chia và hướng cải tiến cho RAIDS 2027

22/12/2026 · Bổ sung cho [đối chiếu 10 nghiên cứu](doi-chieu-10-nghien-cuu-eeg.md) và [rà soát chuẩn hóa điểm số](ra-soat-chuan-hoa-diem-so-2026-12-21.md).

## Kết luận

1. **Bài gần nhất với benchmark CP của ta là EPI-SPA Net (11/2026).** Bài này cũng dùng CHB-MIT liên tục, bỏ riêng từng người và gộp chb01 với chb21. Ta không được viết mình là bên đầu tiên đánh giá như vậy.
2. **Phần còn là của ta:** chạy lại một mạng đồ thị đã công bố dưới nhiều cách chia, đo cả PS, CP và FT với cùng mục tiêu báo giả, và đo tác dụng của W-EWMA trên năm mô hình với ba seed.
3. **Về kiến trúc, log biên độ là thay đổi có căn cứ nhất.** Bốn bài đồ thị EEG đã đọc đều đưa log biên độ phổ vào mạng. DTDGC và Lite dùng biên độ thô.
4. **Về CP, chỗ đáng thử nhất là dữ liệu huấn luyện.** Ta chỉ học từ cơn đầu của mỗi bệnh nhân nguồn, tổng 1.439 giây có cơn, khoảng 1/8 số giây có cơn hiện có.

## Bảng đối chiếu

Số trong bảng do tác giả từng bài công bố. Luật chấm khác nhau nên không xếp hạng trực tiếp với số của ta.

| Bài | Kiến trúc | Cách chia | Kết quả | Điểm cần chú ý |
|---|---|---|---|---|
| **EPI-SPA Net**, [Front. Artif. Intell. 2026](https://doi.org/10.3389/frai.2026.1962680) | Lọc wavelet thực nghiệm, tích chập giãn, siêu đồ thị, đầu capsule; 77.672 tham số; cửa sổ 4 giây | 23 người, bỏ riêng từng người, 970,6 giờ liên tục; ngưỡng chọn trên hai người validation | AUROC 0,886; 97/185 cơn; báo giả gộp 6,51/giờ, trung vị 0,70 | Một seed. Bỏ đồ thị: 105 cơn, 4,77 báo giả/giờ. Không khác có ý nghĩa so với EEGNet hay random forest |
| **Kartali**, [IcETRAN 2026](https://lrss.fri.uni-lj.si/Veljko/docs/Kartali2026EEG.pdf) | TCN nhân quả ba khối, 18 kênh, cửa sổ 1 giây | 10 fold theo người; học từ mọi cơn nguồn, chồng 80% | 78,00% số cơn, 1,59 báo giả/giờ (theo tóm tắt) | Ngưỡng chỉnh riêng cho từng người test, bỏ chb06 khỏi trung bình, chuẩn hóa bằng cả bản ghi |
| **Farooq**, [Sci. Rep. 2026](https://doi.org/10.1038/s41598-026-55673-9) | VAE học nền, đặc trưng thủ công có log biên độ, cây tăng cường | 24 fold, để chb01 và chb21 ở hai fold riêng | AUROC 0,950; độ nhạy cửa sổ 0,551; 4,72 cửa sổ báo giả/giờ | Độ nhạy và AUROC chỉ tính trên 6 ca. AUROC cao vẫn đi cùng độ nhạy vừa phải |
| **ConvNeXt-BiLSTM**, [arXiv 2609.22141](https://arxiv.org/abs/2609.22141) | Tín hiệu thô cộng ảnh wavelet lấy log; 28,26 triệu tham số | Bỏ riêng từng ca trong 14 ca được chọn, có cả chb01 và chb21 | Accuracy 97,51%, AUC 98,02% theo cửa sổ | Khi test chb21, mô hình có thể đã học chb01, là cùng một người |
| **Bioengineering 2026**, [13(12):1515](https://www.mdpi.com/2306-5354/13/12/1515) | 37 đặc trưng, LightGBM | 24 fold; 6.939 cửa sổ, 24,77% có cơn | AUROC 0,835; bắt 106/181 cơn với 165 báo giả/giờ (hai số sau cần kiểm lại trong bảng) | Tập test chọn lọc, không phải EEG liên tục |
| **ECNorm-LSTM**, [CogSci](https://escholarship.org/uc/item/6mt485x8) | Chuẩn hóa từng kênh theo lô rồi LSTM hai lớp | Bỏ riêng từng ca, bỏ chb12 | AUC 82,80% với đoạn 1 giây; độ nhạy 80,26% | Trong phép cắt bỏ, độ nhạy 96,00% có ECNorm, 38,20% với LayerNorm, 12,60% khi bỏ |
| **EvoBrain**, [arXiv 2509.15857](https://arxiv.org/abs/2509.15857) | Log biên độ STFT, Mamba theo thời gian rồi đồ thị động | TUSZ theo người; CHB-MIT lấy ngẫu nhiên 15% trong từng người (cần kiểm lại) | AUROC 0,877 trên TUSZ 12 giây (cần kiểm lại) | Phần CHB-MIT không phải kiểm tra trên người mới |
| **DGDCN**, [Bioengineering 2025](https://www.mdpi.com/2306-5354/12/8/832) | Log biên độ FFT, attention, đồ thị học được, tích chập giãn | TUSZ | AUC 88,7 (12 giây) và 90,4 (60 giây) | Ở đoạn 60 giây, bỏ tích chập giãn làm AUC giảm 2,2 |
| **NeuroGNN**, [arXiv 2405.09568](https://arxiv.org/abs/2405.09568) | Log biên độ FFT, GRU hai chiều, đồ thị lai | TUSZ | AUROC 0,847 | Bỏ thông tin không gian giảm nhiều nhất, còn 0,818 |
| **SzCORE**, [arXiv 2505.18191](https://arxiv.org/abs/2505.18191) | 28 thuật toán | 65 người, 4.360 giờ giữ kín | F1 theo cơn cao nhất 32% | Hầu hết đội tự báo cáo cao hơn kết quả thật |
| **NeuroAdapt-Bench**, [arXiv 2604.16926](https://arxiv.org/abs/2604.16926) | Thích nghi khi test cho mô hình nền | Tách người, 5 seed, chấm cửa sổ | T3A là cách duy nhất tăng trung bình | Không đo hiệu chỉnh điểm số và không đo báo giả theo giờ |
| **Ferrara**, [Sensors 2025](https://mdpi.com/1424-8220/25/9/2715) | CNN nhỏ, hai kênh riêng từng người | PS, bỏ riêng từng bản ghi | Balanced accuracy 0,83; khoảng 0,1 báo giả/giờ | Có thể học từ bản ghi sau cơn test, khác cách học từ cơn đầu của ta |
| **EpiDeNet**, [arXiv 2309.07135](https://arxiv.org/abs/2309.07135) | CNN nhỏ cho thiết bị đeo | PS, bỏ riêng từng phần, một nhóm bệnh nhân CHB-MIT | 1,18 báo giả/giờ sau làm trơn ba cửa sổ | Không dùng đủ 23 người |

## Các bài này nói gì về mô hình của ta

- **Đồ thị chưa chứng minh được lợi ích trên CHB-MIT.** EPI-SPA Net bỏ siêu đồ thị mà vẫn bắt nhiều cơn hơn và báo giả ít hơn, dù khác biệt không có ý nghĩa. Trên TUSZ, NeuroGNN và DGDCN lại có lợi từ đồ thị. Kết luận hợp lý: lợi ích phụ thuộc dữ liệu và cách chia.
- **Chuẩn hóa theo thang đo của từng người quan trọng.** Kartali chuẩn hóa theo bản ghi, ECNorm theo lô. Ta dùng trung bình và độ lệch chuẩn của tập train. Phép thử trước của ta cho thấy tăng biên độ gấp đôi làm tỷ lệ báo nhầm từ 5% lên 36–53% ở cả sáu mô hình. Nếu làm, phải dùng thống kê chỉ từ quá khứ.
- **Nhiều kết quả CP cao có một chỗ dễ hơn ta:** chỉnh ngưỡng trên người test, chọn bệnh nhân, chấm trên cửa sổ chọn lọc hoặc để chb01 và chb21 ở hai phía.
- **W-EWMA vẫn là biến thể của ý tưởng năm 2013.** Các benchmark thích nghi và SzCORE đã đọc không đo riêng bước này, nên phần đo đạc của ta vẫn có giá trị.

## Hướng cải tiến, theo thứ tự ưu tiên

| Ưu tiên | Việc | Lý do | Điều kiện để giữ |
|---|---|---|---|
| 1 | Lite với log biên độ phổ | Khớp với bốn bài đồ thị; không thêm tham số | Trên 6 ca đầu, AUROC không giảm và số cửa sổ cơn bắt được ở 0,1% báo nhầm tăng ở đa số ca, cả PS và CP |
| 2 | Học CP từ mọi cơn nguồn, tăng tổng số nhãn | Ta mới thử nhiều cơn nhưng giữ nguyên số nhãn; AUROC gần như không đổi ở bốn trong năm mô hình. Chưa thử tăng số nhãn | Chạy cho cả Lite, DTDGC, EEGNet, DeepConvNet. Báo như thí nghiệm riêng |
| 3 | Chuẩn hóa đầu vào theo quá khứ của chính bệnh nhân | Biên độ khác nhau giữa người; các bài trên đều xử lý ở đầu vào | Thử sau mục 1, vì log cộng W-EWMA có thể đã xử lý phần lớn |
| 4 | Ngữ cảnh quá khứ 16–32 giây | LookAroundNet có lợi với 64 giây quá khứ | Để sau hội nghị nếu không kịp |

**Không nên làm cho hạn 01/01/2027:** thêm Mamba, capsule, siêu đồ thị hay mô hình nền. Các khối này đã có người làm, tốn thời gian chạy ba seed, và chưa có bằng chứng giúp đúng chỗ ta đang yếu.

## Phù hợp với RAIDS 2027

[Trang kêu gọi bài](https://raids.eai-conferences.org/2027/call-for-papers/) có nhóm AI đáng tin cậy, hỗ trợ quyết định lâm sàng và AI cho sức khỏe. Không có nhóm riêng về benchmark. [Danh sách bài nhận năm 2026](https://raids.eai-conferences.org/2026/accepted-papers/) có XAI-FedEEG về phát hiện cơn, vài bài benchmark và Adaptive-TranAD về thích nghi khi test. Hội nghị không công bố tỷ lệ nhận.

Khung bài nên giữ: kiểm toán cách chia → benchmark liên tục → W-EWMA → Lite như một bản rút gọn có giới hạn rõ. Phần mở đầu cần nói rõ hệ quả của việc đánh giá sai đối với AI y tế, vì đó là chủ đề của hội nghị.

Quy định dễ quên: hạn nộp 01/01/2027, bài đầy đủ 12–22 trang chưa tính tài liệu tham khảo, PDF ẩn danh, có mô tả thay thế cho hình và bảng, không dùng hình do AI tạo, và khai báo việc dùng mô hình ngôn ngữ ngoài sửa câu chữ.

## Việc cần sửa trong bản thảo

1. Thêm EPI-SPA Net, SzCORE, Farooq, NeuroAtlas và Johny vào phần liên quan.
2. Không viết "first continuous cross-patient benchmark".
3. Thêm một bảng chấm theo luật EPI-SPA Net: không cho dung sai trước và sau cơn, báo giả tính trên mỗi giờ ghi, kèm trung vị theo người. Làm được từ điểm số đã lưu, không cần huấn luyện.

## Chưa xác minh

- Các số có ghi "cần kiểm lại" lấy từ bản tóm lược tự động của trang, chưa đối chiếu với bảng gốc.
- Bài DGDCN: chưa đọc được số của baseline trong bảng.
- Chưa có thông tin XAI-FedEEG ngoài tên bài.

## Thử nghiệm bổ sung: Lite thua ở đâu?

Tính lại từ điểm số đã lưu, không huấn luyện. Đây là phép thử thăm dò. [Mã và kết quả](../../results/99_archive_and_pilots/q99_pilot/).

**PS, ngưỡng tốt nhất riêng cho từng người, 1 báo giả/giờ, điểm số gốc, làm trơn 10 giây (% số cơn):**

| Mô hình | Seed 7 | Seed 11 | Seed 23 |
|---|---:|---:|---:|
| Lite | 82 | 76 | 73 |
| DeepConvNet | 61 | 67 | 76 |
| EEGNet | 57 | 56 | 61 |

Ngưỡng này dùng nhãn của người test nên chỉ để chẩn đoán, không phải kết quả.

**PS, ngưỡng lấy từ người khác, 1 báo giả/giờ, quy trình chấm của bài (% số cơn):**

| Lite | Seed 7 | Seed 11 | Seed 23 |
|---|---:|---:|---:|
| W-EWMA | 71,3 | 60,3 | 60,9 |
| Q99: trừ phân vị 99% quá khứ của chính người đó | 84,5 | 78,7 | 66,1 |

Tính theo người, Q99 hơn W-EWMA 3,8 điểm, khoảng tin cậy 95% từ −6,4 đến +13,8, p = 0,33. Phần tăng chủ yếu từ chb15, chb24 và chb08, còn chb02 giảm mạnh. Bốn mô hình còn lại kém hơn khi dùng Q99 thay W-EWMA. Trên CP, Lite không tăng theo tổng số cơn. Chưa đủ để gọi là cải tiến.
