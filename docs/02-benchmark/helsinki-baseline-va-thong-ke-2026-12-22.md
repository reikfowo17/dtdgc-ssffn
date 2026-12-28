# Helsinki: chạy baseline và cách kiểm định

22/12/2026, bổ sung Lite ngày 23/12 · Viết trước khi có kết quả của cả ba mô hình trên Helsinki.

## Chạy gì

EEGNet, DeepConvNet và DTDGC-Lite (5 giây ngữ cảnh), seed 7, đủ 79 hồ sơ, 5 chế độ (CP, PS, FT60, FT180, FT300). Cùng chương trình `src/benchmark/clean_benchmark.py` và cùng tham số với CHB-MIT: tối đa 128 cửa sổ mỗi lớp mỗi hồ sơ nguồn, CP 15 epoch, PS 100, FT 30. DTDGC seed 7 đã có sẵn.

Khác biệt do dữ liệu, không do ta chọn:

| | CHB-MIT | Helsinki |
|---|---|---|
| Đơn vị độc lập | 23 người | 79 trẻ, 46 trẻ có cơn để đo CP, 39 trẻ cho PS |
| Nhãn cơn | Một bộ nhãn | Ít nhất 2 trong 3 chuyên gia đồng ý |
| Phần test của PS | Phần còn lại của tệp và các tệp sau | Phần còn lại của cùng một bản ghi |

## Chuẩn hóa điểm

- **Chính:** điểm gốc và W-EWMA (τ=900 s, cắt 3σ, khởi động 300 s), giữ nguyên tham số của CHB-MIT, áp cho mọi mô hình.
- **Phụ lục:** MAD. MAD cao nhất trên Helsinki, nhưng ta biết điều đó sau khi xem kết quả test của Helsinki, nên không được đổi nó thành phương pháp chính.
- Không chỉnh tham số trên Helsinki.

## Cách kiểm định

- Đơn vị là người, không phải cửa sổ hay cơn.
- Khoảng tin cậy 95% theo phân phối t trên chênh lệch từng người, kèm Wilcoxon và Holm cho nhóm so sánh chính.
- Nhóm so sánh chính trên Helsinki: DTDGC trừ EEGNet, DTDGC trừ DeepConvNet và Lite trừ DTDGC, ở CP và PS, độ nhạy tại 1 báo giả/giờ với W-EWMA (6 phép so).
- TOST chỉ dùng khi muốn nói hai mô hình tương đương. Biên cho Helsinki đặt trước là ±5 điểm. Trên CHB-MIT kết quả đã biết, nên TOST ở đó chỉ là thăm dò.
- Một seed không đo được dao động do huấn luyện.

## Kiểm tra khoảng tin cậy trên số liệu CHB-MIT

Độ phủ thật của khoảng 95%, mô phỏng bằng cách rút người từ 15 bộ chênh lệch đã có (2.250 lần mỗi cỡ mẫu):

| Số người | Bootstrap phần trăm | Khoảng t |
|---:|---:|---:|
| 5 | 66,4% | 82,1% |
| 23 | 88,5% | 91,3% |
| 46 | 93,1% | 93,9% |

Chênh lệch bắt cơn theo người, W-EWMA, 1 báo giả/giờ, 3 seed:

| So sánh | Chênh lệch | Bootstrap | Khoảng t | Biên nhỏ nhất đạt TOST |
|---|---:|---:|---:|---:|
| PS: DTDGC − DeepConvNet | −8,8 | [−18,2; −1,5] | [−17,8; 0,2] | 16,3 |
| FT300: DTDGC − DeepConvNet | −1,6 | [−9,3; 5,0] | [−9,3; 6,1] | 8,0 |
| FT300: DTDGC − TCN | −1,1 | [−4,3; 1,6] | [−4,4; 2,2] | 3,9 |
| FT300: DTDGC − EEGNet | +3,2 | [−0,9; 8,6] | [−2,0; 8,4] | 7,5 |
| FT300: DTDGC − Lite | +11,9 | [3,3; 23,7] | [1,0; 22,9] | 21,0 |

Hệ quả: câu "DTDGC ngang DeepConvNet ở FT300" chưa được chứng minh. Cách viết đúng là "chưa phát hiện khác biệt". PS so với DeepConvNet cũng chuyển từ "có khác biệt" sang "sát ngưỡng".

## Kết quả sơ bộ: AUROC, 23/12/2026

EEGNet và DeepConvNet đã xong 79/79. Đây chưa phải chỉ số chính, xem phần độ nhạy bên dưới. AUROC của hai baseline chép từ màn hình (1 chữ số thập phân, `results/archive/raw_runs/colab/resume_s7/helsinki_auroc_from_screen.txt`). Tập trẻ được chấm trùng khớp với DTDGC ở cả 5 chế độ.

| Chế độ | Số trẻ | DTDGC | EEGNet | DeepConvNet | DTDGC − EEGNet | DTDGC − DeepConvNet |
|---|---:|---:|---:|---:|---:|---:|
| CP | 46 | 60,9 | 64,0 | 63,1 | −3,0 [−6,4; 0,4] | −2,2 [−5,5; 1,1] |
| PS | 39 | 71,3 | 71,2 | 72,4 | +0,1 [−3,5; 3,7] | −1,1 [−4,5; 2,2] |
| FT60 | 38 | 67,3 | 66,7 | 67,2 | +0,6 [−3,4; 4,6] | 0,0 [−3,4; 3,5] |
| FT180 | 32 | 69,6 | 68,7 | 69,1 | +0,8 [−3,8; 5,4] | +0,5 [−3,3; 4,2] |
| FT300 | 26 | 71,1 | 68,6 | 68,5 | +2,5 [−2,8; 7,8] | +2,6 [−3,9; 9,1] |

Khoảng t 95%, một seed. Chưa phát hiện khác biệt ở chế độ nào. Không viết là "tương đương": biên ±5 đã đặt cho độ nhạy, không phải AUROC.

## Chỉ số chính: độ nhạy tại 1 báo giả/giờ, W-EWMA, 23/12/2026

File điểm từng giây đã tải về `results/<nhóm>/helsinki/` (EEGNet, DeepConvNet 79/79; Lite 8/79 lúc 11:37). Nhãn và thứ tự giây trùng khớp với DTDGC ở mọi bản ghi. Ngưỡng chọn trên các trẻ khác, lưới ngưỡng của `src/benchmark/fa_calibration.py` như trên CHB-MIT. Độ nhạy lấy trung bình theo trẻ có cơn.

| So sánh | Số trẻ | DTDGC | Baseline | Chênh lệch, khoảng t 95% | p (t) | p (Wilcoxon) |
|---|---:|---:|---:|---:|---:|---:|
| CP: DTDGC − EEGNet | 46 | 35,5 | 30,2 | +5,3 [−4,9; 15,5] | 0,297 | 0,116 |
| CP: DTDGC − DeepConvNet | 46 | 35,5 | 19,9 | +15,6 [6,2; 25,0] | 0,002 | 0,002 |
| PS: DTDGC − EEGNet | 39 | 30,0 | 42,5 | −12,5 [−21,3; −3,7] | 0,007 | 0,011 |
| PS: DTDGC − DeepConvNet | 39 | 30,0 | 38,8 | −8,8 [−17,5; 0,0] | 0,051 | 0,083 |

Gộp mọi cơn, kèm báo giả/giờ thực tế: CP DTDGC 28,9% (0,91), EEGNet 20,4% (0,90), DeepConvNet 19,1% (0,83); PS DTDGC 16,9% (1,11), EEGNet 30,4% (0,98), DeepConvNet 26,0% (1,03).

Holm cho 6 phép so (2 phép Lite − DTDGC còn chờ), tính theo trường hợp xấu nhất: CP so với DeepConvNet vẫn có ý nghĩa ở cả hai kiểm định (0,010). PS so với EEGNet có ý nghĩa theo t (0,034) nhưng không theo Wilcoxon (0,052).

### Độ bền khi đổi lưới ngưỡng và mức báo giả

Lưới gốc thưa, nên chạy lại bằng lưới dày (105 mức logit) như một phép kiểm tra, không thay cho phân tích chính. Chênh lệch trung bình theo trẻ, W-EWMA:

| So sánh | 1 FA/h, lưới gốc | 1 FA/h, lưới dày | 2 FA/h, lưới gốc | 2 FA/h, lưới dày |
|---|---:|---:|---:|---:|
| CP: DTDGC − EEGNet | +5,3 | +3,9 | +8,8 | +5,0 |
| CP: DTDGC − DeepConvNet | +15,6 * | +16,6 * | +6,5 | +3,2 |
| PS: DTDGC − EEGNet | −12,5 * | −4,2 | +0,9 | +5,0 |
| PS: DTDGC − DeepConvNet | −8,8 | +1,1 | −1,1 | +3,7 |

\* khoảng t 95% không chứa 0, chưa hiệu chỉnh.

Đọc kết quả:

- DTDGC bắt được nhiều cơn hơn DeepConvNet ở trẻ chưa gặp tại 1 FA/h, bền khi đổi lưới, nhưng không còn rõ tại 2 FA/h. AUROC của DTDGC ở đây lại không cao hơn (60,9 so với 63,1), nên lợi thế nằm ở vùng điểm cao, không ở toàn dải.
- Phần thua ở PS phụ thuộc lưới ngưỡng: dùng lưới dày thì khoảng tin cậy chứa 0. Không viết thành kết luận.
- Một seed. Trên CHB-MIT không thấy DTDGC hơn DeepConvNet, nên chưa được coi là quy luật chung.
