# V1 + Channel Conv thay đổi gì so với Ma et al.?

19/12/2026 · [Bảng 13 lượt](README.md) · [Cơn bỏ sót và nhiễu](phan-tich-loi.md)

**Nên giữ V1 + Channel Conv làm ứng viên chính cho bài hội nghị.** Thiết kế giảm 73,65% tham số so với Original của nhóm và thêm ngữ cảnh quá khứ. Hai ca pilot chưa đủ để kết luận cải thiện phát hiện cơn trên người mới. Câu hỏi đáng kiểm chứng là liệu ngữ cảnh nhiều giây có duy trì được độ nhạy khi thay phép chiếu phổ lớn bằng phép trộn kênh dùng chung trọng số hay không.

## Paper gốc nói gì?

Rui Ma, Binghao Shi, Mengxue Liu và Yanjiang Wang, [*Dual-topology dynamic graph convolution-based spatial-spectral feature fusion network for patient-specific seizure detection*](https://doi.org/10.1007/s40747-026-02358-5), Complex & Intelligent Systems 12:240, 2026. Trang dưới đây tính theo PDF 19 trang `D:\NCKH\s40747-026-02358-5.pdf`. Đối chiếu theo phần mô tả, chú thích hình, phương trình và bảng. Không xác nhận trực quan từng cạnh trong hình. Nhóm cài đặt độc lập, có [giải thích bổ sung qua email](../../docs/author-reply.md).

Trang 11 mô tả huấn luyện riêng từng người, cửa sổ 1 giây, cơn đầu cho huấn luyện, 400 giây mỗi loại trong 5 loại và chồng 50% khi thiếu mẫu train. Paper chọn 6 trẻ ở Helsinki. Tác giả báo accuracy theo cửa sổ. Benchmark của nhóm đo thêm phát hiện cơn trên EEG liên tục của người mới. Không dùng 99,44% của Bảng 1 làm mốc cho độ nhạy CP.

| CHB-MIT, Bảng 3 trang 9 | Accuracy 2 lớp (%) | 3 lớp (%) | 5 lớp (%) |
|---|---:|---:|---:|
| MAGSCN | 98,67 | 98,09 | 96,60 |
| DTDGCN | 98,11 | 97,38 | 95,94 |
| Ghép hai nhánh | 98,89 | 98,63 | 96,68 |
| Thêm SSFFN chưa có MTCN | 99,49 | 98,87 | 97,49 |
| Thêm MTCN | 99,68 | 99,22 | 97,87 |

Trong Bảng 3, thêm MTCN tăng 0,19 / 0,35 / 0,38 điểm. Bảng 5 trang 12 so MTCN 97,87% với LSTM 97,48% và Bi-GRU 97,21%. Paper đã xét mô hình hóa thời gian. Điểm phân biệt của V1 là học trên chuỗi đặc trưng của nhiều cửa sổ 1 giây sau hợp nhất. Bảng 1 trang 8 và Bảng 6 trang 15 báo 99,44 / 98,89 / 97,87%, khác hai ô đầu của hàng cuối Bảng 3. Giữ nguyên từng bảng, chưa rõ lý do chênh lệch.

Trang 12 đến 15 so sáu cấu trúc graph và chọn hai nhánh ngang, dọc song song. Thử nghiệm đó chưa tách giá trị của phép lấy trung bình điện cực trong phương trình (12) khi chuyển bệnh nhân. Trang 17 và 18 nêu giới hạn dữ liệu riêng từng người, attention chỉ dựa vào phương sai và xử lý offline. V1 + Channel Conv giải quyết một phần chi phí tham số và thêm lịch sử. Giới hạn về attention và tổng quát hóa vẫn cần kiểm tra.

## Đối chiếu theo từng khối

| Paper | Original của nhóm | V1 + Channel Conv |
|---|---|---|
| Trang 4 và phương trình (1) đến (3): 18 kênh, lọc 0,5 đến 50 Hz, phương sai từng kênh, hai FC và sigmoid | [channel_gate](../../src/models.py#L283) tính phương sai trên 256 mẫu sau chuẩn hóa train, nhân trọng số trước cả hai nhánh. Dùng `FP2-F8` theo email thay cho `Fp2-P8` trong phần văn bản. | Giữ nguyên. Chuẩn hóa từng giây về phương sai 1 ngay trước gate sẽ làm mất thông tin mà gate sử dụng. |
| (4): MAGSCN ghép nhánh chính với nhánh depthwise và pointwise rồi shuffle | [MAGSCN](../../src/models.py#L9) dùng kernel 5 ở nhánh depthwise. | [MultiScaleMAGSCN](../../src/models.py#L54) dùng ba kernel 5, 19, 51 mẫu trên trục thời gian trong một giây. Ghép, chiếu 1×1, BN, GELU, cộng nhánh chính, shuffle và pooling. |
| (5) đến (11): Morlet 3-3, năm dải, embedding rồi GCN ngang và dọc | [ScaleBank và DualTopologyGraph](../../src/spectral_graph.py#L32) dùng lưới 150 scale, chọn phần thuộc năm dải, nén theo dải bằng FC. [Montage](../../src/montage.py#L9) nối láng giềng theo hàng và chuỗi, cộng identity sau chuẩn hóa đối xứng. | Giữ nguyên. Đặc trưng thay đổi theo EEG, hai ma trận kề lưu dưới dạng buffer. Không có cạnh học lại theo từng mẫu. |
| (12): ghép các dải, global mean pooling rồi FC | [DTDGCN.forward](../../src/spectral_graph.py#L104) lấy trung bình 18 điện cực rồi chiếu 320 thành 3.584 và sắp thành 56 × 64. | Ghép 5 × 18 thành 90, giữ 64 tọa độ đặc trưng. `Conv1d(90,56,1)` trộn 90 đầu vào thành 56 đầu ra trước fusion. |
| (13) đến (20): attention hai chiều, ModernTCN, FFN và residual | [SSFFN](../../src/models.py#L231) dùng chung Q/K/V, cộng hai ma trận attention 56 × 56 rồi áp vào từng nhánh. [ModernTCNBlock](../../src/models.py#L33) dùng kernel 51 và 5. | Giữ nguyên SSFFN và ModernTCN. Ma trận attention có trục đặc trưng, không phải attention qua 5 giây. |
| Đầu phân loại | [Original](../../src/models.py#L289) trải phẳng 112 × 64, phân loại từng giây. | [CausalMultiScaleContext](../../src/models.py#L80) ghép mean và max, chiếu 224 thành 112, cộng ba nhánh có vùng tiếp nhận 1, 3, 5 giây. Nhánh 5 giây dùng ba mốc t, t−2, t−4. Đệm trái lặp giây đầu. |

`width=64`, `features=56`, các kernel, lưới tần số cụ thể và cách ánh xạ nhãn là lựa chọn của bản cài đặt. Paper không cung cấp đầy đủ cấu hình để xác minh từng trọng số hay kích thước. V1 Full seed 7 cũ không ghi `readout` trong JSON. Phân loại bản này theo tài liệu thí nghiệm. Runner bản kết hợp phải có `arch=dtdgc`, `temporal=multiscale`, `context_s=5`, `readout=channel_conv`, không có ghi đè trái với stem đa tỷ lệ và context nhân quả.

## Giảm tham số có ý nghĩa gì?

Đếm trực tiếp các tham số PyTorch với `cwt=scales150`, hai lớp. Bảng 9 trang 17 của Ma báo khoảng 1.428.000 tham số và 50 ms suy luận theo thiết lập riêng. Mốc so sánh dưới đây là cùng code của nhóm.

| Cấu hình | Nhánh không gian | Nhánh phổ | Gate + fusion | Đầu phân loại | Tổng |
|---|---:|---:|---:|---:|---:|
| A · Original | 1.512 | 1.335.807 | 63.164 | 14.338 | 1.414.821 |
| B · Channel Conv | 1.512 | 190.439 | 63.164 | 14.338 | 269.453 |
| C · V1 Full | 5.124 | 1.335.807 | 63.164 | 114.018 | 1.518.113 |
| D · V1 + Channel Conv | 5.124 | 190.439 | 63.164 | 114.018 | 372.745 |

Phép chiếu gốc dùng 1.150.464 tham số. Nó có thể trộn các tọa độ đặc trưng sau khi đã mất chỉ số điện cực ở bước trung bình. Channel Conv dùng 5.096 tham số. Mỗi cặp dải tần và kênh có trọng số riêng nhưng cùng ma trận trộn áp dụng ở cả 64 tọa độ. Lớp này không trộn trực tiếp giữa các tọa độ. Đó là đánh đổi về khả năng biểu diễn, không chỉ là nén tham số.

Chỉ tính phép nhân cộng của hai lớp chiếu cho một giây, bỏ qua bias và pooling: `320 × 3.584 = 1.146.880` so với `90 × 56 × 64 = 322.560` MAC. Chi phí CWT, graph, fusion và context vẫn còn. [predict_stream](../../src/window_benchmark.py#L202) mã hóa từng giây theo batch rồi ghép cả block trước khi gọi `forward_all`. Đầu context nhân quả ở độ phân giải giây chưa chứng minh hệ thống chạy online với bộ nhớ giới hạn. Trễ phát hiện theo giây khác thời gian thực thi theo ms.

## Pilot ghép cặp: hai ca, seed 7

Đã ghép nhãn và thời gian giữa A, B, C, [D](../99_archive_and_pilots/ablation_s7_local_pilots/v1_channel_conv_local/results/) trên từng ca. B lấy từ ZIP đủ 24 ca. AP tính từ logit. Cột cuối lấy `events` trong JSON, smoothing 10 giây và ngưỡng 0,5 theo [luật thô](../../src/window_benchmark.py#L133). Không so trực tiếp với mức sau hiệu chỉnh của bảng 13 lượt.

| Ca | Cấu hình | AUROC % | AP % | Độ nhạy cửa sổ % | Đặc hiệu % | Cơn bắt được | FA/h thô |
|---|---|---:|---:|---:|---:|---:|---:|
| chb11 | A | 96,09 | 86,50 | 97,96 | 46,26 | 2/2 | 16,48 |
| chb11 | B | 94,04 | 75,10 | 93,11 | 78,02 | 2/2 | 15,68 |
| chb11 | C | 97,81 | 91,30 | 94,13 | 94,15 | 2/2 | 8,44 |
| chb11 | D | 97,10 | 91,51 | 96,81 | 74,68 | 2/2 | 26,13 |
| chb21 | A | 67,58 | 0,63 | 37,76 | 83,87 | 3/3 | 9,09 |
| chb21 | B | 63,27 | 0,57 | 6,99 | 98,11 | 0/3 | 0,55 |
| chb21 | C | 63,98 | 0,51 | 9,79 | 96,02 | 0/3 | 5,27 |
| chb21 | D | 66,08 | 0,67 | 4,20 | 99,18 | 0/3 | 0,49 |

`chb11`: D giữ AP gần C nhưng số báo giả mỗi giờ tăng hơn ba lần. `chb21`: D tăng AUROC 2,10 điểm so với C nhưng vẫn bỏ cả ba cơn. Ngưỡng cố định có thể phản ánh khác biệt về thang điểm. Không dùng hai ca để chọn ngưỡng hay xếp hạng toàn bộ benchmark.

## Điều kiện để gọi là cải tiến

1. **Hiệu quả tham số đã xác nhận.** Đo tiếp thời gian suy luận, bộ nhớ đỉnh và thông lượng cùng phần cứng, batch và độ dài luồng. Báo riêng chi phí khởi động và chi phí mỗi giây mới.
2. **Hiệu quả phát hiện còn mở.** Ghép cùng người và seed 7, 11, 23. Báo `D−A`, `B−A`, `D−C` và tương tác `(D−C)−(B−A)` tại FA/h thực tương đương, kèm CI theo người, Event-F1, độ trễ, cơn ngắn và mất kênh. Nếu muốn khẳng định giữ hiệu năng, xác định trước biên không thua kém. Giá trị p lớn chưa đủ chứng minh tương đương.
3. **Tách cơ chế khi cần.** Mean5 cũng đổi pooling và đầu phân loại. So V1 Full với Mean5 còn thay cả stem lẫn context. Nếu muốn quy lợi ích cho từng khối, giữ readout và context cố định rồi đổi riêng stem; tiếp theo giữ stem cố định và đổi mean sang causal. EEGNet 5 giây kiểm tra lợi ích lịch sử bên ngoài họ graph.
4. **Chốt phạm vi bài.** Nếu D duy trì độ nhạy với ít tham số hơn, nhấn mạnh đánh đổi chi phí và hiệu năng. Nếu D giảm độ nhạy hoặc tăng báo giả, lấy đánh giá CP và phân tích lỗi làm kết quả chính. Ưu tiên validation độc lập theo người và đối chứng lấy mẫu nhiều cơn cùng ngân sách trước khi thêm khối mới.
