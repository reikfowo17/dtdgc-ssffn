# DTDGC-SSFFN: khả năng tái lập toàn bộ thí nghiệm

Phạm vi: [Ma et al., 2026](https://doi.org/10.1007/s40747-026-02358-5), Bảng 1–2. Hai bảng chính có 30 ca ghi EEG × 3 bài toán (2/3/5 lớp) = 90 cấu hình chính. Các so sánh DCN/EEGNet/TCN, ablation mô-đun, biến thể graph, so sánh ModernTCN/LSTM/Bi-GRU, t-SNE, attention maps và số tham số/thời gian là giai đoạn sau.

## Kiểm kê dữ liệu, chưa huấn luyện thêm

### CHB-MIT

Đọc toàn bộ 24 `*-summary.txt` và đối chiếu `RECORDS`, `RECORDS-WITH-SEIZURES` trên bản sao S3 công khai của [PhysioNet v1.0.0](https://physionet.org/content/chbmit/1.0.0/). Đây là kiểm kê nhãn, không phải xác nhận tất cả EDF đã được đọc.

- Có **198 cơn** trong các summary, so với **184** trong mô tả của paper. Không suy ra tác giả bỏ cơn nào chỉ từ hai tổng số. `RECORDS` trả **686 đường dẫn EDF**, gồm 22 của `chb24`; summary cho 676 EDF vì [summary `chb24`](https://physionet.org/files/chbmit/1.0.0/chb24/chb24-summary.txt) chỉ liệt kê 12 EDF có nhãn cơn và không có giờ bắt đầu/kết thúc bản ghi. Cần xác minh 10 EDF còn lại trước khi đưa vào mẫu số thời lượng không cơn. Trang mô tả PhysioNet ghi 664 EDF; số này khớp với số đường dẫn sau khi bỏ 22 EDF `chb24` khỏi `RECORDS` đã tải.
- **0/24 ca** có thể tạo đủ 400 cửa sổ ictal 1 s phân biệt chỉ từ cơn đầu với bước 0,5 s: cơn đầu dài 9–171 s, cho 17–341 cửa sổ. Lấy lặp có hoàn lại là một lựa chọn của bản độc lập, chưa xác minh ở tác giả. **16/24 ca** có dưới 400 cửa sổ của dải 40–60 phút trước onset trong chính EDF chứa cơn đầu; phiên bản 5 lớp cần xử lý bản ghi trước đó hoặc khai báo không đủ dữ liệu.
- `chb06`, `chb12`, `chb24` có lần lượt **3, 2, 2 cơn** trong chính EDF chứa cơn đầu. Nếu bỏ cả file train khỏi test, mất tổng cộng **4 cơn sau**. Nếu chia bên trong EDF, phải kiểm tra trùng cửa sổ và tách đoạn trước khi áp dụng bộ lọc hai chiều, hoặc quy định rõ biên xử lý khác.
- Đã sửa parser và trình tải cho [`chb02_16+.edf`](https://physionet.org/files/chbmit/1.0.0/chb02/chb02-summary.txt) và các tiền tố `chb17a/b/c` trong thư mục `chb17`. Parser đã đọc được cả 24 summary; 686 đường dẫn danh mục qua kiểm tra tạo URL. Yêu cầu HTTP theo byte xác nhận hai URL đại diện `chb02_16%2B.edf` và `chb17a_03.edf` có phản hồi `206`.
- `RECORDS-WITH-SEIZURES` ghi `chb07_18.edf`, nhưng không có sidecar cơn cho `_18`. Sidecar `_19.edf.seizures` có marker WFDB tại mẫu 3.504.128 và 3.540.736 (256 Hz), tức `[13688, 13831)` s, khớp summary. Khi dựng manifest độc lập, dùng `_19` theo hai nguồn nhãn cấp file.

### Helsinki Neonatal EEG

Đọc ba CSV annotation 1 Hz A/B/C từ [Zenodo v3](https://doi.org/10.5281/zenodo.2547147) cho sáu ca ở Bảng 2. Chỉ đếm các giây có giá trị 0/1 của cả ba người khi hợp nhất, rồi đếm đoạn dương liên tiếp; chưa áp dụng luật nối cơn, loại cơn ngắn hay khoảng cách tối thiểu. Đây là số **đoạn dương** theo phép đếm, không phải khẳng định số cơn lâm sàng chính thức.

| Ca | Riêng A / B / C | Cả 3 đồng ý | Ít nhất 2/3 | Ít nhất 1/3 |
|---|---:|---:|---:|---:|
| `eeg1` | 25 / 42 / 36 | 28 | 29 | 46 |
| `eeg13` | 5 / 6 / 6 | 5 | 6 | 6 |
| `eeg21` | 1 / 1 / 1 | 1 | 1 | 1 |
| `eeg46` | 0 / 0 / 4 | 0 | 0 | 4 |
| `eeg51` | 4 / 1 / 8 | 1 | 1 | 11 |
| `eeg66` | 2 / 2 / 2 | 2 | 2 | 2 |

`eeg21` chỉ có một đoạn dương ngay cả khi dùng hợp của ba nhãn; theo cách đếm này không còn cơn thứ hai để test. `eeg46` chỉ có đoạn dương trong nhãn C. `eeg51` có nhiều đoạn theo A/C nhưng chỉ một theo đồng thuận. Paper báo kết quả cho cả ba ca. Cần hỏi rõ nguồn nhãn, cách chọn hoặc cắt cơn, và liệu Helsinki có thực sự tách theo cơn như đoạn setup chung hay dùng ngoại lệ. Không tự chia một cơn thành train/test để điền bảng.

Ba CSV được tải lại và khớp checksum MD5 trong [API của Zenodo](https://zenodo.org/api/records/2547147). `eeg13` có 15.416 giây nhãn hợp lệ ở cả ba CSV, với 6 đoạn dương theo đa số. SHA-256 của các tệp dùng để đếm:

- `annotations_2017_A.csv`: `d5b2b97ac7aade36492c3b17c5853bb2c84c57a22d802ae2c5fdda5aba14bb50`
- `annotations_2017_B.csv`: `444a0ad579fcaa69d1caa520a72510da9fcd31ff734d5cefbf6fb04e95977c44`
- `annotations_2017_C.csv`: `f8e1075bb07aca99bc37aaa28dc0a8feffb66681384d1ccaa4a60c6934de87e1`

`eeg66` là ứng viên pilot Helsinki: cả ba chuyên gia đánh dấu hai đoạn cơn `[4032, 4887)` và `[8462, 9343)` s. Dải preictal 60 phút của cơn thứ hai bắt đầu tại giây 4862 và giao với **25 giây ictal của cơn train**. Khi giữ cơn đầu nguyên vẹn, loại 25 giây này khỏi preictal test; ghi rõ ranh giới trước khi lọc và cắt cửa sổ.

## Đề xuất pilot CHB-MIT 2/3/5 lớp

Kiểm kê thử trên timeline công khai, dùng cửa sổ 1 s không overlap để **đếm ứng viên**, chưa lấy mẫu và chưa đọc tín hiệu. Điểm chia là cuối cơn đầu: phần trước điểm chia cho train, phần sau cho test, kể cả khi hai phần cùng EDF. Nếu một giây có thể nhận nhiều nhãn, ưu tiên ictal, sau đó chọn dải preictal theo onset kế tiếp. Cửa sổ không có nhãn preictal và nằm trong vòng 60 phút sau cuối cơn được loại khỏi bài toán phân giai đoạn. Khoảng ngắt bản ghi không tạo cửa sổ.

- `chb01` có **6.603 / 1.193 / 1.200 / 1.200 / 40** cửa sổ train theo thứ tự interictal / Pre-I / Pre-II / Pre-III / ictal. Test có **98.434 / 5.243 / 6.809 / 6.950 / 402**, cùng 17.914 giây bị loại theo quy tắc trên. Đây là split đề xuất cho đa lớp; mẫu số khác lượt binary liên tục trước đó.
- **15/23 ca** có đủ cả năm nhãn ở cả train lẫn test theo phép đếm này; **14/23** còn đáp ứng ít nhất 400 ứng viên train cho mỗi nhóm không ictal. `chb24` chưa đếm vì summary không có giờ EDF. `chb06` và `chb12` thiếu cả interictal lẫn Pre-I ở train; phù hợp để kiểm tra pipeline báo thiếu lớp và giữ các cơn test cùng EDF, không phù hợp làm pilot 5 lớp chính.
- Bắt đầu với `chb01`, rồi dùng `chb02` kiểm tra khả năng áp dụng sang ca khác. Dùng chung manifest gốc để ánh xạ sang 3/2 lớp, áp dụng lựa chọn mẫu đã ghi trước cho từng bài toán. Tách tín hiệu theo ranh giới train/test **trước** bộ lọc hai chiều, fit chuẩn hóa chỉ trên mẫu train, khóa seed và số epoch trước khi chấm test, rồi lưu số lượng theo lớp, confusion matrix, macro-F1 và điểm dự đoán. Bổ sung kết quả binary liên tục riêng để theo dõi báo giả/giờ trên toàn thời lượng.

## Thứ tự triển khai

1. **Xác nhận protocol:** xin danh sách cửa sổ và cấu hình gốc; ưu tiên `chb01` 2 lớp để xác nhận phép chấm, ba ca Helsinki nêu trên để xác nhận cách chia, và cách sinh 400 mẫu ictal. Xem [audit `chb01`](../results/03-p1-chb01-gpu-diagnostic/protocol-audit.md).
2. **Bản độc lập có thể làm ngay:** xây manifest theo ca, đọc EDF tuần tự để tiết kiệm đĩa, và lưu điểm từng EDF để chạy tiếp khi gián đoạn. Chốt quy tắc nhãn 5 lớp, suy ra 3/2 lớp theo quy tắc ghi trước, tách đoạn không giao nhau, báo rõ ca/nhóm không đủ hỗ trợ và mẫu số. Giữ kết quả test liên tục hiện có làm mốc, không dùng nó chọn split hoặc ngưỡng cho bản tái lập.
3. **Đối chiếu mô hình:** montage và hai ma trận kề, cấu hình CWT/MAGSCN/SSFFN/ModernTCN, tham số theo cùng cấu hình 5 lớp, quy tắc z-score và checkpoint. Hiện runner chỉ hỗ trợ CHB-MIT 2 lớp; chưa có runner Helsinki hoặc đánh giá đa lớp.
4. **Tái tạo bảng:** chạy pilot CHB-MIT 2/3/5 lớp, kiểm tra nhãn và số đếm; sau đó chạy rộng trên các ca đủ điều kiện. Với Helsinki, xác minh nhãn và split trước khi chạy các ca vướng. Lưu phiên bản dữ liệu, manifest, config, seed, checkpoint, logit, cách gộp metric. Chạy ablation và tái tạo các hình sau khi Bảng 1–2 đã ổn định.

Dung lượng đo được: khoảng 1,67 GB trống ở C:, 3,25 GB ở D:, RTX 3050 Laptop 4 GiB. CHB-MIT công bố khoảng 42,6 GB, nên máy hiện tại cần xử lý từng EDF hoặc dùng ổ/máy khác. Kết quả hiện có là `chb01` 2 lớp theo protocol độc lập; chưa có kết quả huấn luyện mới trong đợt kiểm kê này.
