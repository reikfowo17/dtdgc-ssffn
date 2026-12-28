# Trả lời của tác giả (Rui Ma, China University of Petroleum) và cách repo áp dụng

Email trả lời cho [câu hỏi tái lập](cau-hoi-gui-tac-gia.md). Tác giả không công bố dữ liệu thô và code. Runner: `python -m src.original.reproduction.author_run` ([author_protocol.py](../../src/original/reproduction/author_protocol.py), [author_run.py](../../src/original/reproduction/author_run.py)).

## Tác giả xác nhận

| # | Nội dung trong email | Cách cài trong repo |
|---|---|---|
| 1 | Các cơn cách nhau dưới 1 giờ được coi là một đợt. `chb01` train trên `chb01_03` + `chb01_04`. Test 500 s lấy ngẫu nhiên từ `chb01_15`, `21`, `26`, cửa sổ trượt 1 s, 400 s không cơn. | `episodes()` gộp các cơn có khoảng cách < 3600 s. `split_files()` lấy các file của đợt đầu làm train, file test lấy theo danh sách của tác giả. Test được rút 20 lần, mỗi lần 500 cửa sổ 1 s. |
| 2 | Tính F1 từ confusion matrix, cho từng nhãn rồi lấy trung bình. | `author_run.scores()`: precision/recall/F1 theo từng lớp, sau đó lấy macro. |
| 3 | Thiếu dữ liệu thì bổ sung bằng cửa sổ chồng và nhiễu Gaussian trắng. Lớp không cơn của bài toán 2 lớp gộp tiền cơn và giữa các cơn. | `draw_training()`: cửa sổ 1 s, rồi cửa sổ lệch 0,5 s, rồi bản sao có nhiễu. `TASK_MAPS[2]`. |
| 4 | Thứ tự kênh theo mục Data Preprocessing; ma trận kề theo Eq. 7–8; wavelet scale = 150; sau khi chia dải dùng FC để nén scale; điện cực là `FP2-F8`. | `ScaleBank` (cmor3-3, 150 scale, FC nén scale theo từng dải δ/θ/α/β/γ của paper), `--cwt scales150`. Thứ tự `CHANNELS` đã trùng với paper. |
| 5 | ModernTCN: xem paper gốc và repo `luodhhh/ModernTCN`. | Chưa đổi; `SSFFN.temporal` vẫn là bản xấp xỉ (DWConv kernel 9). |

Timeline `chb01` sau khi gộp có 5 đợt: {03, 04} (khoảng cách 2.039 s), {15, 16} (2.850 s), {18}, {21}, {26}. Tác giả không giải thích vì sao bỏ `16` và `18` khỏi test.

## Giả định của repo (tác giả không nói rõ)

- **Nhãn theo đợt.** Tiền cơn I/II/III là 60–40 / 40–20 / 20–0 phút trước *onset của đợt*. Mọi giây không phải cơn và không phải tiền cơn đều là interictal, kể cả khoảng giữa hai cơn trong cùng đợt và sau cơn. Không loại post-ictal, vì file test của tác giả có dữ liệu sau cơn.
- **Train 2000 s.** Lấy 400 cửa sổ mỗi loại trong 5 loại (theo paper), chỉ từ các file của đợt đầu. Nếu thiếu cả một loại thì mới mở rộng sang file trước đó. Với `chb01`, cả 5 loại đều nằm trong `03` + `04`. Riêng lớp cơn chỉ có 67 s: lấy cửa sổ 1 s và 0,5 s được 133 cửa sổ phân biệt, 267 cửa sổ còn lại là bản sao có nhiễu.
- **Nhiễu.** Độ lệch chuẩn nhiễu = 0,1 × độ lệch chuẩn từng kênh của clip (`--noise-std`).
- **Test 3/5 lớp.** Lấy 100 cửa sổ mỗi loại (5 × 100 = 500 s). Ba file test không có tiền cơn I, nên với loại thiếu, repo bổ sung file ghi ngay trước mỗi file test (`14`, `20`, `25`). Test 2 lớp chỉ dùng ba file của tác giả.
- **Chuẩn hóa.** z-score theo kênh, fit trên tập train. Batch 32, Adam, 200 epoch. lr 0,01 theo paper và 1e-4 để so sánh.
- **Lặp test.** Tập test 500 s được rút 20 lần (seed khác nhau) và báo mean ± std. Ngoài ra repo cũng báo kết quả trên *toàn bộ* cửa sổ ứng viên (`test_all_candidates`) để kiểm tra độ nhạy theo cách lấy mẫu.

## Còn mở

- 400 s không cơn trong test được lấy đều trên các file, hay chia theo tỉ lệ tiền cơn/giữa các cơn?
- Bài toán 3/5 lớp dùng tập test nào, và có gộp cơn như vậy cho mọi ca không?
- Khoảng cách các scale CWT. Repo dùng lưới tuyến tính `f_k = k·fs/300`, kiểu `totalscal` phổ biến.
- Cấu hình block ModernTCN (kernel lớn, số block).

## Kết quả `chb01` (seed 7, 200 epoch, RTX 3050, khoảng 9,5 phút/run)

Test 500 s, rút 20 lần, đơn vị %, macro theo từng nhãn:

| Bài toán | lr | Acc | Pre | F1 | AUC | Sen | Bảng 1 (Acc / F1) |
|---|---|---:|---:|---:|---:|---:|---:|
| 2 lớp | 0,01 | 94,50 ± 0,84 | 92,14 | 91,23 ± 1,33 | 90,43 | 90,43 | 99,65 / 98,94 |
| 2 lớp | 1e-4 | 95,65 ± 1,00 | 93,20 | 93,23 ± 1,48 | 97,79 | 93,31 | |
| 3 lớp | 0,01 | 48,11 ± 2,23 | 57,20 | 48,07 | 60,89 | 50,14 | 99,02 / 98,52 |
| 3 lớp | 1e-4 | 58,01 ± 1,73 | 53,65 | 53,02 | 70,33 | 52,51 | |
| 5 lớp | 0,01 | 36,27 ± 1,31 | 36,33 | 34,83 | 60,16 | 36,27 | 97,73 / 97,62 |
| 5 lớp | 1e-4 | 39,52 ± 1,36 | 38,41 | 38,37 | 69,58 | 39,52 | |

- Với lr 0,01, bài toán 3 và 5 lớp phân kỳ: loss cuối là 1.466 và 3.680. Bài toán 2 lớp hội tụ về loss 0 nhưng AUC thấp hơn.
- Với lr 1e-4, loss train về 0 ở cả 3 bài toán, tức mô hình học thuộc 2000 mẫu train nhưng tổng quát hóa kém sang các tiền cơn của đợt khác.
- Trên toàn bộ ứng viên (`test_all_candidates`, 9.525 cửa sổ của 3 file test), bài toán 2 lớp ở lr 1e-4 đạt Acc 96,76, nhưng macro-F1 chỉ 77,96 vì có 234 cửa sổ cơn so với 9.291 cửa sổ nền.
- So với protocol cũ (Acc 95,1 / 80,1 / 46,8), làm theo email **không** đưa kết quả lên gần Bảng 1. Bài toán 2 lớp tương đương; bài toán 3/5 lớp còn thấp hơn.
