# CP: cùng số mẫu, một cơn hay nhiều cơn nguồn?

20/12/2026 · [Tiến độ hiện tại](../00-tien-do/tien-do-hien-tai.md) · [Benchmark chính](chia-du-lieu-va-kiem-tra-output.md)

**Câu hỏi:** Nếu giữ nguyên ngân sách mẫu của từng ca nguồn, lấy mẫu từ nhiều cơn thay vì cơn đầu có giúp phát hiện cơn trên người mới không? Ở seed 7, V1 Full đạt AUROC cửa sổ PS 93,30% và CP 81,86%. Khoảng cách đó chưa cho biết nguyên nhân. Hai chế độ khác cả bệnh nhân, số mẫu, chuẩn hóa và lịch huấn luyện.

## Đối chiếu cách đánh giá CP năm 2026

Tổng quan chọn lọc bổ sung cho [10 nghiên cứu EEG](../01-tai-lieu-lien-quan/doi-chieu-10-nghien-cuu-eeg.md). Đây là mô tả do tác giả công bố, chưa phải kết quả tái lập của nhóm.

- [Lian & Wen](https://doi.org/10.1142/S0129065727500390), §3.1.1 và §4.2.7: 22 người, gộp 01/21, bỏ 24. Chọn quy tắc 4/6 cửa sổ 2 giây trên validation nguồn. Báo 149/165 cơn và 2,4 báo giả/24 giờ trên 930,6 giờ. Phân loại đoạn chọn sẵn và phát hiện liên tục là hai phép đo khác nhau.
- [Ghoul et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13807812/), Patient-Independent Cross-Patient Validation: 23 fold ngoài, 5 fold trong theo người, gộp 01/21 ở cả hai vòng. Học bất thường từ nền, chấm toàn bộ timeline đích. Đây là ví dụ về tách người, không phải mô hình dùng nhiều cơn dương.
- [Tiwary et al.](https://doi.org/10.1007/s00521-026-12518-w), §5.4: LOSO trên CHB-MIT, validation nguồn. Không ghép recall trên đoạn biết biên với FA/h khi quét liên tục.
- [Farooq et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC13530247/), Classification và Threshold and alarm calibration: giữ các cửa sổ cơn đã tuyển vào train, giới hạn nền 20:1, chọn ngưỡng trên validation nguồn. Chỉ 6/24 ca có cửa sổ dương trong tập đánh giá đã chuẩn bị.

**Tách theo người và giới hạn cơn nguồn là hai quyết định riêng.** Trong fold test A, dùng cơn sau của B được phép nếu toàn bộ dữ liệu của A bị loại khỏi huấn luyện và chọn tham số. B có thể làm đích ở fold khác, nên phải khởi tạo lại mô hình và chuẩn hóa. Multi không còn thỏa điều kiện chỉ dùng vùng trước mốc của mọi người trong benchmark chính.

Xem [đối chiếu chín bài và SzCORE](../01-tai-lieu-lien-quan/danh-gia-cp-va-hoc-kenh-eeg.md). Yan ghi rõ 01 và 21 ở hai fold khác nhau. Mô tả 24 fold của Ali chưa xác nhận loại đồng thời hai mã. Khi gộp kết quả theo người, không thể sửa ngược việc mô hình đã thấy người đích trong train nếu cách chia ban đầu sai.

## Đối chứng trên 174 cơn

| Nhánh | Tập cơn nguồn đủ điều kiện | Ngân sách và câu hỏi |
|---|---|---|
| A. Limited First | Cơn đầu mỗi mã ca | Benchmark chính. Lưu chính xác các mốc dương và nền của từng nguồn. |
| B. Matched Multi | Mọi cơn nguồn đủ điều kiện | Giữ mốc nền và số mốc dương từng mã ca như A. B trừ A đo tác động của cách phân bổ mẫu qua các cơn, có thể kèm khác biệt về phiên ghi và độ phủ ngữ cảnh. |
| C. Expanded Multi | Cùng tập cơn đủ điều kiện như B | Tăng ngân sách đã định trước. Đối chiếu với B và báo riêng số bước tối ưu để tránh gán tác động của huấn luyện lâu hơn cho số mẫu. |

Nếu số mốc dương ít hơn số cơn, B không thể đại diện mọi cơn. Ghi số cơn thực lấy, số giây tín hiệu duy nhất và số mốc theo từng lớp. Giữ cùng khoảng test, seed và luật chấm cho Original, V1 + CC và EEGNet. Khi chấm A là người đích, mô hình tạo điểm validation trên B là người nguồn cũng phải loại A. [Hiệu chỉnh liên fold hiện tại](hieu-chinh-nguong-fa.md) chưa bảo đảm điều này. Cần tạo dự đoán validation trong từng fold ngoài.

### Kế hoạch Kaggle ngày 20/12/2026

Chạy B riêng cho Original, V1 + CC, EEGNet, DeepConvNet và TCN. Mỗi seed gồm 24 ca × 5 mô hình. Ưu tiên seed 7 rồi 11 và 23 theo thời gian GPU cho phép. Dùng `paired` với toàn bộ danh sách cơn theo thứ tự EDF, lưu tọa độ First/Multi, kiểm tra cùng mốc ở ngữ cảnh 1 và 5 giây. Giữ 15 epoch CP, batch 32, LR 0,001, mỗi mô hình khởi tạo và fit chuẩn hóa độc lập trên nguồn. Dùng cùng bộ lọc và biên test như First. Kiểm tra từng ca bằng dấu kiểm của `cat`, `file_idx`, `block_idx`, `sec` lấy từ First seed 7. Chỉ tổng hợp lượt đủ 24 ca, 174 cơn và 2.491.198 giây. Tách cache, JSON và NPZ khỏi benchmark chính.

Đây là phép so sánh cửa sổ CP và cảnh báo thô theo luật cố định, chưa phải xác nhận ngưỡng bằng nested validation. Lưu logits để kiểm tra sau. Chỉ chạy CP, không tính lại PS, FT hay bộ nhiễu. Khi hết giờ, tra `coverage.json` để biết cặp mô hình và ca còn thiếu. Báo cả những trường hợp Multi giảm so với First.

## Thiết kế trước khi chạy

1. Chia theo người trước lấy mẫu. Dùng `subject()` của benchmark, loại đồng thời `chb01` và `chb21` khi một trong hai là đích theo [PhysioNet](https://physionet.org/content/chbmit/1.0.0/). Không dùng dữ liệu đích để fit, chuẩn hóa hoặc chọn ngưỡng.
2. **First:** dùng `sampled()` của benchmark trên đầu EDF đến hết cơn đầu. Từng ca có `min(128, số giây cơn đầu)` mốc dương và `min(128, số giây trước cơn trong EDF)` mốc nền. Không lặp, không thêm nhiễu.
3. **Multi:** giữ nguyên chính các mốc nền và số mốc dương của First. Chia đều ngân sách dương cho từng cơn, phân phối lại phần dư khi gặp cơn ngắn. Rút không hoàn lại. Ví dụ `chb01`: 40 giây dương ở First thành 20 + 20 từ hai cơn trong pilot. V1 lấy ngữ cảnh lùi 5 giây trong cùng EDF. Số mốc có nhãn bằng nhau nhưng số giây tín hiệu khác nhau do ngữ cảnh chồng và phiên ghi khác nhau.
4. **Pilot local:** chọn trước `chb01` đến `chb06`, lần lượt giữ một người làm test, năm người làm nguồn. Dùng hai cơn đầu mỗi nguồn để hạn chế tải EDF. Test trên cả EDF chứa cơn thứ hai, bắt đầu sau cơn đầu nếu cùng EDF. Giữ mọi giây và cơn sau trong phạm vi đó. Đây là mẫu giàu cơn, không đại diện cho toàn bộ giờ nền. Huấn luyện mới cả hai nhánh, seed 7, 15 epoch CP, batch 32, lr 0,001, cùng cách fit chuẩn hóa. Ưu tiên Original và V1 Full, sau đó đối chứng EEGNet và V1 + Channel Conv.
5. **Đọc kết quả:** chính là chênh lệch AUROC theo người (Multi trừ First); báo thêm AP từ logit và từng ca tăng/giảm. Cảnh báo dùng cấu hình thô cố định: làm trơn 10 giây, ngưỡng 0,5, cùng luật `event_metrics`. Luôn đọc số cơn kèm FA/giờ nền. Không chọn điểm vận hành từ pilot, không so trực tiếp với kết quả hiệu chỉnh 1 hoặc 2 FA/h.
6. **Xác nhận trên toàn bộ CHB-MIT:** dùng tất cả cơn nguồn đủ điều kiện, cùng ngân sách First; test liên tục sau cơn đầu như benchmark 174 cơn. Gộp 01/21 khi tính theo người, chạy nhiều seed và chọn ngưỡng chỉ trên validation nguồn trong từng fold ngoài. Tăng số mẫu là thí nghiệm riêng. Không dùng prediction First có sẵn để giả lập Multi.

Kiểm tra trước khi chạy: `chb06_01.edf` có ba cơn. Khi 06 làm nguồn chỉ rút từ hai cơn đầu. Khi 06 làm đích, đặt lại bộ lọc tại giây 1738 và giữ cả hai cơn sau. Như vậy sáu người có tổng cộng bảy cơn test. Multi giữ một tập con các mốc cơn đầu của First, đổi các vị trí còn lại sang cơn thứ hai theo seed. Lưu tọa độ, số giây tín hiệu trong các cửa sổ và kết quả từng người để kiểm tra lại.

## Kết quả tạm thời ngày 19/12, seed 7

[Pilot](../../results/comparison/pilots/cp_sampling_s7_6cases/) đã lưu 38/48 lượt huấn luyện. Ba mô hình đủ sáu người; V1 + Channel Conv mới có `chb01`. [Mã chạy](../../scripts/cp_sampling/cp_pilot.py) và `manifest.json` trong từng thư mục ghi mẫu đã chọn. 11 EDF khớp SHA-256 của PhysioNet. Với từng người nguồn từ 01 đến 06, First dùng lần lượt 40, 82, 52, 49, 115 và 14 mốc cơn. Multi chia thành 20+20, 41+41, 26+26, 24+25, 57+58 và 7+7. Mỗi nhánh dùng lại cùng 128 mốc nền mỗi người nguồn.

| Mô hình | AUROC First → Multi (%) | AP First → Multi (%) | Số người tăng AUROC |
|---|---:|---:|---:|
| Original | 73,53 → 74,99 | 17,96 → 17,57 | 2/6 |
| EEGNet | 81,25 → 79,45 | 37,25 → 37,76 | 1/6 |
| V1 Full | 80,03 → 84,43 | 31,72 → 40,66 | 6/6 |

Đối chiếu từng JSON V1 Full, chênh lệch AUROC Multi trừ First theo thứ tự `chb01` tới `chb06` là +0,01, +1,93, +9,49, +1,55, +0,48 và +12,95 điểm phần trăm. Dù cả sáu đều tăng, mức tăng ở 01 gần bằng không. Riêng V1 + CC mới có một cặp ở 01, giảm từ 99,69% xuống 97,34%. Chưa thể suy rộng cho 23 người.

**Không dùng số cơn bắt được ở ngưỡng thô để kết luận.** Trên `chb06`, V1 First vượt ngưỡng sau làm trơn 12.192/12.689 giây, Multi 12.432/12.689 giây. Khi gộp khoảng ngắt dưới 30 giây, mỗi nhánh có một cảnh báo phủ cả đoạn. `event_metrics` tính trúng cả hai cơn và 0 báo giả dù AUROC chỉ 26,18% và 39,13%. Cần báo thêm tỷ lệ thời gian báo động và kiểm tra luật chia cảnh báo dài khi xác nhận trên EEG liên tục.

Các lượt tiếp theo ưu tiên Kaggle. Kiểm tra trạng thái và log của cả hai tài khoản trước khi dùng GPU; không chạy huấn luyện trên máy cá nhân khi chưa thống nhất. Các lượt V1 + Channel Conv trên Kaggle với 24 ca là benchmark chính, không thể dùng thay cho năm cặp còn thiếu trong pilot.
