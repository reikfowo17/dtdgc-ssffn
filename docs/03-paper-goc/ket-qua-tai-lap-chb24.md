# Kết quả tái lập DTDGC-SSFFN trên 24 ca CHB-MIT (Ma et al., 2026)

*Bài báo:* Rui Ma et al., *Complex & Intelligent Systems* 12:240 (2026), DOI [10.1007/s40747-026-02358-5](https://doi.org/10.1007/s40747-026-02358-5). *Cập nhật:* 10/12/2026.

Báo cáo này gộp ba nguồn: báo cáo tiến độ của nhóm (08/12/2026), [email trả lời của Rui Ma](phan-hoi-tac-gia.md) và lượt tái lập độc lập trên 24 ca CHB-MIT theo mô tả trong email.

## Tóm tắt

- Làm theo đúng email của tác giả (gộp cơn cách nhau dưới 1 giờ, test 500 s lấy từ file khác, F1 trung bình theo nhãn, nhiễu Gaussian, CWT 150 scale, ModernTCN gốc) **không** thu hẹp được khoảng cách với Bảng 1. Trung bình 24 ca với lr ổn định là **91,9 / 63,9 / 36,5 %** accuracy cho bài toán 2 / 3 / 5 lớp, trong khi bài báo báo cáo **99,44 / 98,89 / 97,87 %**.
- **lr = 0,01 theo bài báo không huấn luyện được** trong bản cài đặt này. Cả 72/72 run đều có loss train vượt 100 tại một thời điểm nào đó, 67/72 run kết thúc với loss > 1, và nhiều run chỉ dự đoán một lớp (accuracy đúng bằng mức đoán ngẫu nhiên: 20 % ở bài toán 5 lớp, 60 % ở bài toán 3 lớp).
- Đến nay, cách duy nhất nhóm tìm được để đạt mức gần Bảng 1 là **cắt cửa sổ chồng 50 % trước rồi mới chia 80/20**, khiến cửa sổ test và train dùng chung nửa tín hiệu. Trên `chb01`, cách này cho 98,0 / 97,6 / 90,2 %. Email lại mô tả tập test lấy từ file khác hẳn, nên đây vẫn chỉ là **giả thuyết**, chưa phải kết luận về cách tác giả làm.

## 1. Bốn bước đã làm

| Bước | Nội dung | Nguồn |
|---|---|---|
| A | Tái lập ban đầu trên 24 ca, chia chặt theo cơn, lấy cơn đầu làm train, test cân bằng theo 5 loại | Báo cáo nhóm, Bảng 1–2 |
| B | Kiểm tra rò rỉ trên `chb01`: chia ngẫu nhiên, giới hạn 400 mẫu/loại, cắt chồng 50 % trước khi chia 80/20 | Báo cáo nhóm, trang 4; `results/original/reproduction/b_chb01_leakage_checks/` |
| C | Gửi câu hỏi cho tác giả; Rui Ma trả lời 5 điểm | [Phản hồi](phan-hoi-tac-gia.md) |
| D | Tái lập lại 24 ca theo email, chạy trên Kaggle 2×T4 với 2 learning rate | `src/original/reproduction/author_run.py`, `results/original/reproduction/d_author_protocol_24cases/` |

## 2. Kết quả trung bình 24 ca (%, mean ± std giữa các ca)

Cột theo thứ tự Acc / Pre / F1 / AUC / Sen. Ở bước D, mỗi ca được chấm trên 20 lần rút ngẫu nhiên tập test 500 s rồi lấy trung bình.

| Bài toán | Nguồn | Acc | Pre | F1 | AUC | Sen |
|---|---|---|---|---|---|---|
| 2 lớp | Bài báo | 99,44 ± 0,43 | 99,07 | 98,24 | 99,91 | 98,46 |
| | A: nhóm, chia chặt | 90,55 ± 5,17 | 90,24 | 83,11 | 92,19 | 80,82 |
| | D: theo email, lr 0,01 | 83,78 ± 16,56 | 78,39 | 74,19 | 77,38 | 77,20 |
| | D: theo email, lr 1e-4 | **91,92 ± 4,33** | 87,55 | 84,92 | 92,32 | 83,83 |
| 3 lớp | Bài báo | 98,89 ± 0,73 | 98,55 | 98,12 | 99,84 | 98,43 |
| | A: nhóm, chia chặt | 59,12 ± 15,98 | 64,00 | 57,39 | 74,55 | 57,93 |
| | D: theo email, lr 0,01 | 55,04 ± 16,47 | 42,41 | 41,82 | 61,22 | 48,53 |
| | D: theo email, lr 1e-4 | **63,94 ± 10,85** | 62,01 | 57,92 | 76,09 | 59,34 |
| 5 lớp | Bài báo | 97,87 ± 0,96 | 97,87 | 97,83 | 99,92 | 97,83 |
| | A: nhóm, chia chặt | 35,69 ± 8,52 | 39,34 | 34,40 | 65,76 | 35,69 |
| | D: theo email, lr 0,01 | 28,55 ± 8,00 | 21,75 | 21,23 | 55,71 | 28,66 |
| | D: theo email, lr 1e-4 | **36,50 ± 5,64** | 38,18 | 34,90 | 67,10 | 36,74 |

Riêng `chb01`, đối chiếu với bước B (accuracy 2 / 3 / 5 lớp):

| Cách chia | 2 lớp | 3 lớp | 5 lớp |
|---|---|---|---|
| Bài báo (Bảng 1) | 99,65 | 99,02 | 97,73 |
| B: cắt chồng 50 % rồi chia 80/20 (có rò rỉ) | 98,00 | 97,60 | 90,20 |
| D: theo email, lr 1e-4 | 95,52 | 56,01 | 38,30 |
| D: theo email, lr 0,01 | 93,82 | 66,51 | 20,00 |

## 3. Accuracy từng ca, bước D

| Ca | 2 lớp: bài báo / lr 0,01 / lr 1e-4 | 3 lớp: bài báo / lr 0,01 / lr 1e-4 | 5 lớp: bài báo / lr 0,01 / lr 1e-4 | File train → test |
|---|---|---|---|---|
| chb01 | 99,65 / 93,82 / 95,52 | 99,02 / 66,51 / 56,01 | 97,73 / 20,00 / 38,30 | 03, 04 → 15, 21, 26 |
| chb02 | 99,59 / 84,36 / 96,26 | 99,22 / 78,50 / 86,54 | 98,14 / 42,23 / 50,26 | 16 → 16+, 19 |
| chb03 | 99,68 / 92,24 / 91,32 | 99,39 / 61,90 / 69,61 | 99,18 / 37,61 / 40,76 | 01 → 34, 35, 36 |
| chb04 | 99,84 / 88,84 / 87,21 | 99,64 / 45,68 / 52,10 | 95,68 / 20,00 / 33,50 | 05 → 08, 28 |
| chb05 | 99,77 / 97,24 / 96,91 | 98,69 / 60,00 / 60,40 | 98,05 / 35,64 / 42,77 | 06 → 16, 17, 22 |
| chb06 | 99,63 / 87,88 / 90,28 | 99,22 / 53,02 / 55,04 | 98,36 / 21,32 / 24,37 | 01 → 10, 13, 24 |
| chb07 | 99,92 / 94,12 / 92,57 | 99,79 / 65,68 / 59,00 | 98,20 / 19,98 / 34,30 | 12 → 13, 19 |
| chb08 | 99,80 / 80,00 / 93,15 | 99,65 / 55,48 / 78,20 | 99,24 / 35,33 / 40,47 | 02 → 11, 13, 21 |
| chb09 | 99,33 / 95,34 / 97,27 | 98,57 / 40,67 / 61,35 | 97,85 / 20,00 / 42,14 | 06 → 08, 19 |
| chb10 | 98,98 / 94,26 / 89,12 | 98,84 / 55,19 / 61,26 | 98,98 / 36,14 / 31,91 | 12 → 31, 38, 89 |
| chb11* | 99,49 / 97,06 / 93,80 | 98,87 / 61,26 / 48,69 | 98,30 / 25,00 / 33,66 | 92 → 99 |
| chb12 | 98,38 / 69,69 / 86,41 | 98,34 / 20,00 / 53,98 | 97,07 / 20,85 / 27,28 | 08 → 33, 36, 42 |
| chb13 | 99,88 / 87,06 / 86,31 | 99,96 / 60,00 / 61,85 | 99,10 / 20,00 / 31,46 | 19 → 58, 59, 62 |
| chb14 | 99,84 / 85,47 / 92,84 | 99,38 / 21,03 / 53,45 | 98,65 / 27,96 / 29,35 | 03, 04 → 11, 17, 27 |
| chb15 | 98,98 / 74,78 / 86,80 | 98,59 / 60,00 / 60,05 | 96,07 / 34,92 / 36,06 | 06 → 40, 46, 52 |
| chb16 | 98,36 / 63,01 / 95,93 | 98,42 / 40,64 / 64,99 | 97,30 / 23,87 / 31,01 | 10, 11 → 14, 16 |
| chb17 | 99,62 / 78,44 / 91,84 | 98,93 / 56,08 / 68,70 | 98,46 / 30,12 / 36,54 | a03 → a04, b63 |
| chb18 | 99,32 / 85,29 / 79,88 | 98,34 / 50,00 / 42,46 | 96,09 / 25,00 / 40,80 | 29, 30 → 32, 35, 36 |
| chb19* | 99,23 / 17,44 / 95,16 | 98,75 / 78,39 / 82,84 | 98,50 / 38,25 / 41,04 | 29 → 30 |
| chb20 | 99,33 / 91,45 / 93,72 | 99,55 / 60,00 / 63,54 | 97,50 / 20,00 / 37,67 | 12 → 13, 16, 68 |
| chb21 | 99,89 / 90,89 / 92,71 | 96,37 / 20,03 / 67,85 | 96,84 / 20,01 / 33,71 | 19 → 20, 21, 22 |
| chb22 | 98,92 / 96,16 / 96,36 | 98,14 / 76,09 / 77,21 | 97,87 / 44,72 / 41,82 | 20 → 25, 38 |
| chb23 | 99,47 / 93,60 / 96,97 | 98,32 / 74,35 / 77,70 | 97,40 / 32,81 / 39,25 | 06 → 08, 09 |
| chb24 | 99,63 / 72,38 / 87,81 | 99,34 / 60,51 / 71,80 | 98,36 / 33,38 / 37,46 | 11 → 15, 17, 21 |

\* `chb11` và `chb19` không có dữ liệu tiền cơn được ghi lại trước đợt cơn đầu (có khoảng ngắt bản ghi), nên được train trên đợt sớm nhất có đủ 5 loại. Đây là chỗ duy nhất lệch khỏi câu chữ "cơn đầu" của bài báo.

## 4. Nhận xét

1. **Cách chia dữ liệu theo email không phải lý do chính gây chênh lệch.** So với bước A, bước D (lr 1e-4) chỉ nhích nhẹ: +1,4 / +4,8 / +0,8 điểm accuracy. Ở bài toán 3 và 5 lớp, khoảng cách với bài báo vẫn còn 35–61 điểm.
2. **Mô hình gần như không phân biệt được các giai đoạn tiền cơn.** AUC macro ở bài toán 5 lớp chỉ đạt 67 %, trong khi bài báo báo cáo 99,92 %. Độ nhạy trung bình theo lớp (lr 1e-4, lần rút test đầu tiên) là: giữa các cơn 36 %, tiền cơn I 25 %, tiền cơn II 22 %, tiền cơn III 26 %, cơn 72 %. Như vậy, chỉ lớp cơn được nhận ra tương đối tốt; bốn lớp không có cơn bị nhầm lẫn với nhau.
3. **lr 0,01 làm việc huấn luyện mất ổn định.** Kết quả của cùng một cấu hình còn thay đổi theo GPU: `chb01` bài toán 2 lớp đạt 89,9 % trên RTX 3050 nhưng 93,8 % trên T4. Bài báo không nêu batch size, cách chuẩn hóa hay gradient clipping, nên cần hỏi thêm tác giả.
4. **Giả thuyết rò rỉ (bước B) vẫn đứng vững.** Chỉ khi cửa sổ test và train dùng chung một nửa tín hiệu, các lớp tiền cơn mới tăng vọt từ 17–47 % lên 81–93 % trên `chb01`. Tuy vậy, email mô tả tập test lấy từ file khác, nên chưa thể khẳng định tác giả đã làm theo cách này.
5. **Số liệu `eeg21` trong bài báo tự mâu thuẫn, kể cả khi tính F1 trung bình theo nhãn.** Bài báo báo cáo F1 = 99,99 % với Precision = 99,34 % ở bài toán 3 lớp. F1 trung bình 99,99 % đòi hỏi F1 từng lớp đạt khoảng 99,97 % trở lên. Khi đó precision và recall của từng lớp phải từ khoảng 99,94 % trở lên, nên precision trung bình không thể là 99,34 %. Vì vậy, cách tính F1 mà tác giả nêu trong email không giải thích được con số này.

6. **Ma trận nhầm lẫn tác giả gửi kèm email** ([ảnh](ma-tran-nham-lan-tac-gia.png)) có 5 lớp, chuẩn hóa theo hàng. Các ô là bội của 0,01, phù hợp với giả định 100 cửa sổ mỗi lớp nhưng không xác nhận được cỡ mẫu từ ma trận làm tròn. Với giả định này, kết quả tương ứng 493/500 mẫu đúng, Acc = Sen trung bình = 98,6 %, Precision trung bình = 98,61 %, F1 trung bình = 98,60 %. Chưa xác nhận đây là lần chạy nào vì số này khác dòng `chb01` của Bảng 1 (97,73 %). Ma trận cho 98–99 % ở ba lớp tiền cơn, trong khi bản tái lập chỉ đạt 21–26 %.
7. **Cách tính chỉ số trong Bảng 1 cần hỏi lại.** Với tập test cân bằng như ma trận trên, Acc phải bằng Sen trung bình theo lớp. Thế nhưng ở bài toán 5 lớp, hầu hết các dòng của Bảng 1 lại có Acc = Pre và F1 = Sen, còn Acc ≠ Sen (ví dụ `chb02`: 98,14 = 98,14 và 98,44 = 98,44; `chb03`: 99,18 = 99,18 và 98,77 = 98,77). Precision lấy trung bình kiểu micro luôn bằng accuracy, nên cột Pre có thể đã được tính theo cách đó. Việc F1 bằng Sen thì khó xảy ra với một tập test cân bằng. Đây mới là quan sát, chưa phải kết luận.

## 4b. Thí nghiệm cách chia dữ liệu (chb01–08, lr 1e-4)

Cả bốn cấu hình dùng chung model (CWT 150 scale + ModernTCN), 200 epoch và seed 7; chỉ cách chia khác nhau. Kernel Kaggle: `heon29/dtdgc-ssffn-split-ablation`.

- **V1, theo email:** train trên file đợt đầu, test 500 s rút từ các file khác (bước D, trung bình 20 lần rút).
- **V3, pool-train-augment:** sinh 500 mẫu mỗi loại *trong các file train* (cửa sổ 1 s, thêm cửa sổ lệch 0,5 s, rồi bản sao có nhiễu nếu thiếu), **sau đó** chia ngẫu nhiên 400/100.
- **V4, pool-all-augment:** như V3, nhưng gom cả file train và file test của email.
- **V5, pool-all-overlap:** cắt chồng liên tục bước 0,5 s trên tất cả các file, lấy 500 cửa sổ đầu mỗi loại rồi chia 400/100 (lặp lại bước B với model mới).

Accuracy trung bình 8 ca (%), kèm F1 macro trong ngoặc:

| Cấu hình | 2 lớp | 3 lớp | 5 lớp |
|---|---|---|---|
| Bài báo (24 ca) | 99,44 | 98,89 | 97,87 |
| V1, theo email | 92,90 (84,8) | 64,61 (60,5) | 38,09 (35,8) |
| V3, pool-train-augment | 99,28 (98,9) | 86,20 (83,2) | 59,95 (59,8) |
| V4, pool-all-augment | 98,22 (97,3) | 78,97 (75,1) | 50,83 (50,4) |
| V5, pool-all-overlap | 98,12 (97,1) | **93,20** (92,0) | **75,60** (75,5) |

Độ nhạy từng lớp ở bài toán 5 lớp (%, trung bình 8 ca):

| Cấu hình | Giữa cơn | Tiền cơn I | Tiền cơn II | Tiền cơn III | Cơn |
|---|---|---|---|---|---|
| V1 | 49,9 | 20,0 | 23,8 | 26,9 | 71,7 |
| V3 | 58,9 | 46,4 | 43,8 | 51,2 | 99,5 |
| V4 | 50,0 | 35,9 | 37,0 | 34,9 | 96,4 |
| V5 | 82,6 | 65,5 | 66,5 | 70,0 | 93,4 |

Accuracy 5 lớp từng ca (chb01→chb08): V1 38/50/41/34/43/24/34/41; V5 89/69/74/87/68/72/83/65.

Nhận xét:

1. **Sinh mẫu trước rồi mới chia làm accuracy tăng mạnh.** Ở bài toán 5 lớp, V1 đạt 38 %; V3 đạt 60 %; V5 đạt 76 %. Bài toán 2 lớp lên khoảng 98–99 %, ngang Bảng 1. Đây là cùng một model và cùng số epoch, nên khoảng chênh đến từ cách chia.
2. **Mức tăng tỉ lệ với mức trùng lặp giữa train và test.** V5 chia sẻ một nửa tín hiệu giữa các cửa sổ kề nhau nên cao nhất. V3 có 33–84 trên 500 mẫu test là bản sao có nhiễu của cửa sổ train; riêng lớp cơn gần như toàn bản sao, nên độ nhạy lớp cơn đạt 99,5 %. V4 lấy mẫu trên nhiều file hơn, ít bản sao hơn (0–53), nên thấp hơn V3.
3. **Cả V5 vẫn còn thấp hơn Bảng 1 khoảng 22 điểm ở bài toán 5 lớp.** Vậy cách chia giải thích được phần lớn khoảng cách ở bài toán 2–3 lớp, nhưng chưa đủ cho bài toán 5 lớp. Những khác biệt còn lại có thể đến từ chi tiết chưa rõ (batch size, chuẩn hóa, mức nhiễu, số mẫu sinh ra) hoặc từ cách tính chỉ số (mục 4, ý 7).
4. **Kết quả này chưa chứng minh tác giả đã chia theo V3–V5.** Email mô tả tập test lấy từ file khác (V1). Thí nghiệm chỉ cho thấy: nếu chia theo file như email, bản tái lập không đạt gần Bảng 1; nếu sinh mẫu trước rồi chia, kết quả tiến gần hơn nhiều. Nên hỏi tác giả xác nhận thứ tự "sinh mẫu → chia" hay "chia → sinh mẫu".
5. Mỗi ô chỉ là 1 seed, 1 lần rút test (V3–V5) trên 8 ca; khoảng ±2–5 điểm giữa các lần chạy là bình thường.

## 5. Giả định và giới hạn

- Các điểm bài báo và email đều không nói rõ: batch size 32; z-score fit trên tập train; mức nhiễu bằng 0,1 × độ lệch chuẩn từng kênh; lưới scale tuyến tính `f_k = k·fs/300`; ModernTCN dùng kernel lớn 51 + kernel nhỏ 5, ffn_ratio 2, dropout 0,1; ma trận kề dựng lại từ Fig. 4; bài toán 3/5 lớp test 100 cửa sổ mỗi loại, bổ sung file liền trước khi thiếu tiền cơn I; với các ca ngoài `chb01`, file test được chọn ngẫu nhiên tối đa 3 đợt sau đợt train. Xem [giả định của nhóm](phan-hoi-tac-gia.md).
- Mỗi cấu hình chỉ chạy 1 seed (seed 7). Tập test 500 s là nhỏ: độ lệch chuẩn giữa 20 lần rút test vào khoảng 1–2 điểm.
- Bước D chưa bao gồm Helsinki.

## 6. Đề xuất bước tiếp

1. Gửi email tiếp cho tác giả, hỏi 4 điểm: confusion matrix gửi kèm là của ca nào và lần chạy nào; Precision và Sensitivity trong Bảng 1 được lấy trung bình kiểu micro hay macro (vì Acc = Pre và F1 = Sen); batch size và cách chuẩn hóa; mức nhiễu Gaussian và cách xử lý khi lr 0,01 phân kỳ. Thêm câu hỏi thứ năm từ mục 4b: cửa sổ chồng và bản sao có nhiễu được sinh trước hay sau khi tách train/test.
2. Chạy thêm 3 seed với lr 1e-4 để có khoảng tin cậy.
3. Cập nhật mục 2 trong báo cáo nhóm: tách rõ cách làm của nhóm với cách tác giả đã xác nhận, và sửa câu "lấy mẫu lặp lại" thành "cửa sổ chồng + nhiễu Gaussian".

## Tái tạo kết quả

```
python -m src.original.reproduction.author_run --case-dir data/chb01 --task 5 --lr 0.0001 --output out.json
python -m src.original.reproduction.author_table --data-dir data --out results/x -- --lr 0.0001
```

Kernel Kaggle (private): `heon29/dtdgc-ssffn-author-protocol-lr001` và `heon29/dtdgc-ssffn-author-protocol-lr1e4`. Kết quả từng ca: `results/original/reproduction/d_author_protocol_24cases/lr0.01/`, `lr1e-4/`. Thí nghiệm cách chia: `python -m src.original.reproduction.author_table ... -- --lr 0.0001 --split pool-all-overlap` (hoặc `pool-train-augment`, `pool-all-augment`); kết quả ở `results/original/reproduction/e_split_leakage_chb01-08/results/<split>/all/`.
