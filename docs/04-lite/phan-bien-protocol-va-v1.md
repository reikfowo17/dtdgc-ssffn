# Phản biện về cách chia dữ liệu và cải tiến V1

> Ghi chú ngày 15/12/2026. Cập nhật phần hiệu chỉnh ngày 19/12. Đối chiếu [tiến độ hiện tại](../99-luu-tru/tien-do-cp-2026-12-20.md) trước khi dùng các kế hoạch bên dưới.

Mục tiêu là đoán trước những gì phản biện sẽ hỏi, kèm số liệu đã đo và cách xử lý. Tài liệu viết trước khi chốt mục tiêu bài tạp chí về kiến trúc cải tiến (28/12), nên cách định vị bài ở mục M5 không còn dùng.
Mỗi nhận định có nhãn: **đo** (chạy trên dữ liệu thật), **suy luận** (đọc code), hoặc **đoán**.

## 1. Cách chia hiện tại (đọc từ `src/benchmark/clean_benchmark.py`)

- **CHB-MIT:**
  - Tìm file đầu tiên có cơn.
  - Vùng train gồm từ đầu file đó đến hết cơn đầu tiên.
  - Vùng test gồm phần còn lại của file đó và mọi file sau nó.
  - Các file trước file có cơn đầu tiên không được dùng ở đâu cả.
- **Helsinki:** train là `[0, kết thúc cơn đầu tiên)` nếu sau đó còn cơn. Ca chỉ có một cơn thì chỉ chạy CP.
- **Dữ liệu train của từng model:**
  - **CP:** mỗi bệnh nhân nguồn đóng góp tối đa 128 giây mỗi lớp, lấy từ vùng train của họ, tức chỉ từ cơn đầu tiên. Loại cả cặp chb01/chb21.
  - **PS:** 400 giây mỗi lớp lấy từ vùng train của chính bệnh nhân. Lớp nào thiếu thì lặp lại mẫu và thêm nhiễu 10 %.
  - **FT60/180/300:**
    - Bắt đầu từ model CP.
    - Lấy tối đa một nửa ngân sách là giây cơn đầu tiên. Phần còn lại là **những giây nền sớm nhất** của bản ghi.
- **Hiệu chỉnh FA/h:** chọn hậu nghiệm trên dự đoán từ các fold khác. Xem [phạm vi độc lập](../02-benchmark/hieu-chinh-nguong-fa.md).

## 2. Phản biện có thể hỏi gì

### MAJOR

**M1. 28 % dữ liệu CHB bị bỏ.** (đo)
- 272,9 trên 983,7 giờ nằm trước file có cơn đầu tiên, nên không dùng để train cũng không dùng để test.
- Vài ca bị bỏ gần hết: chb11 bỏ 32/35 giờ, chb19 bỏ 27/30 giờ, chb18 bỏ 28/36 giờ.
- Phản biện sẽ hỏi hai câu:
  - Tại sao bỏ? Một hệ thống cá nhân hóa thực tế sẽ có sẵn những giờ nền này để train PS.
  - Tại sao không đưa chúng vào test của CP?
- Cách xử lý:
  - Ghi rõ đây là lựa chọn bảo thủ, dùng mốc thời gian chung cho mọi model, và nêu con số 28 %.
  - Thêm biến thể PS dùng nền trước cơn đầu tiên.
- Không cần dừng các lần chạy đang chạy, vì mọi cấu hình dùng cùng cách chia.

**M2. Giới hạn nguồn có làm giảm hiệu năng CP?** (giả thuyết)
- First giới hạn một cơn và tối đa 128 mốc mỗi lớp trên mỗi **mã ca** nguồn. Với 22 hoặc 23 mã ca nguồn, trần hai lớp là 5.632 hoặc 5.888 mốc. Số thực thấp hơn vì cơn ngắn. Các cửa sổ ngữ cảnh 5 giây có thể chồng nhau.
- [LOPO tách theo người](../01-tai-lieu-lien-quan/danh-gia-cp-va-hoc-kenh-eeg.md). Có thể dùng nhiều cơn nguồn. Tên cách chia không cho biết số cơn thực sự được lấy mẫu.
- Giữ First làm benchmark chính để so CP, PS và FT trên cùng vùng test sau cơn đầu. [Đối chứng Multi](../02-benchmark/cp-first-vs-multi.md) thay đổi số cơn nguồn trước khi tăng số mẫu. Chưa có kết quả Multi trên toàn bộ 23 người.

**M3. So sánh trên các tập ca khác nhau.** (đo)
- Các model chạy trên số ca khác nhau:
  - CHB: PS 24 ca, FT300 22 ca.
  - Helsinki: CP 79 ca, PS 39 ca, FT300 26 ca.
- Khi chỉ xét 26 ca Helsinki mà cả 4 model đều có, tại 1 FA/h:

  | Model | Trên tập ca riêng của model | Trên 26 ca chung |
  |---|---|---|
  | CP | 22,2 % / 1,02 FA/h | 23,0 % / 1,69 FA/h |
  | PS | 30,1 % / 1,44 FA/h | 31,5 % / 1,73 FA/h |
  | FT60 | 32,5 % / 0,83 FA/h | 28,5 % / 0,94 FA/h |
  | FT300 | 24,2 % / 1,14 FA/h | 24,2 % / 1,14 FA/h |

- Trên tập chung, FT300 lại **thấp hơn** FT60 và PS.
- Trên CHB, thứ hạng không đổi khi chuyển sang 22 ca chung.
- Cách xử lý: mọi bảng so sánh giữa các model phải dùng tập ca chung. Việc này không tốn GPU.

**M4. Chỉ chạy 1 seed, không có khoảng tin cậy, và cỡ mẫu nhỏ.** (đo, suy luận)
- 24 ca CHB thực chất là 23 người, vì chb01 và chb21 là cùng một người.
- 5 ca chỉ có 2 cơn test (chb02, 07, 17, 19, 22), nên độ nhạy từng ca chỉ nhận 0, 50 hoặc 100 %.
- chb12 (40 cơn) và chb15 (20 cơn) chiếm khoảng 1/3 tổng số cơn, nên chi phối số gộp.
- Cách xử lý:
  - Không tốn GPU: Wilcoxon ghép cặp và bootstrap khoảng tin cậy theo **người**, gộp chb01 với chb21; báo cáo thêm median theo người.
  - Nếu còn GPU: chạy thêm 2 seed cho baseline và V1, khoảng 26 giờ GPU.

**M5. Tính mới của V1.** (đoán)
- Stem đa thang thời gian cộng với đầu nhân quả 5 s dùng tích chập giãn là các kỹ thuật quen thuộc, giống TCN.
- Ở venue phương pháp, đây sẽ là điểm yếu.
- Cách xử lý: trình bày bài như một nghiên cứu audit và benchmark có kiểm soát. V1 là một cải tiến được đo nghiêm túc, có ablation và có đối chứng "thêm dữ liệu đầu vào".

### MINOR

**m1. Dữ liệu nền của FT không đại diện.** (suy luận)
- FT chỉ lấy những giây nền sớm nhất của bản ghi, ví dụ 30 giây đầu với FT60.
- Phần đầu bản ghi thường nhiều nhiễu do mới gắn điện cực, và các giây liền nhau rất giống nhau.
- Cách xử lý: ghi rõ trong bài, và lấy mẫu nền rải đều nếu chạy lại.

**m2. Ngân sách nhãn của PS và FT không ngang nhau.** (đo)
- PS dùng toàn bộ nhãn của vùng train: median 54 giây cơn và 34 phút nền. Ca ít nhất chỉ có 9 giây cơn (chb16) và 94 giây nền (chb20).
- FT60 chỉ dùng 60 giây nhãn.
- Cách xử lý: thêm bảng ngân sách nhãn của từng model.
- Việc lặp mẫu (chb16 lặp khoảng 44 lần) cũng giải thích vì sao PS quá tự tin và xác suất bị bão hòa ở 1,0.

**m3. Ca pilot của V1 cũng là ca test.** (suy luận)
- Cấu hình V1 được thử trên chb01, 06, 12, 20 trước khi chạy đủ.
- Cách xử lý: ghi rõ trong bài, và khóa cấu hình V1 từ ngày 15/12, không chỉnh thêm sau khi có kết quả.

**m4. Hiệu chỉnh dùng vùng test của bệnh nhân khác.** (suy luận)
- Không chọn trực tiếp trên nhãn test của đích. Tuy nhiên, các mô hình CP tạo dự đoán để hiệu chỉnh có thể đã học từ đích. Cần tách validation theo người bên trong từng fold để loại đường phụ thuộc này.
- Cách xử lý: gọi đúng tên phương pháp. Báo cáo các trường hợp vượt ngân sách FA/h, ví dụ CP trên 26 ca chung ở Helsinki là 1,69 FA/h.

**m5. Đọc kết quả ablation phải đúng cặp.** (suy luận)
- `mean5` dùng cùng lớp pooling với V1 (mean+max, Linear) nhưng khác baseline. Các cặp so sánh đúng:
  - `stage2` với `mean5`: tách riêng phần mô hình hóa thời gian.
  - `mean5` với baseline: đo tác dụng của thêm 5 s đầu vào cộng đầu pooling mới.
  - `stage1` với baseline: tách riêng stem đa thang.

**m6. EEGNet dùng chung siêu tham số với DTDGC.** (suy luận)
- EEGNet dùng chung lr 1e-3, 15 epoch, 128 clip mỗi lớp mỗi bệnh nhân, không được tinh chỉnh riêng.
- Phản biện có thể nói đây là baseline yếu. Cách trả lời: mọi model có cùng ngân sách, và nêu rõ trong bài.

## 3. Những điểm đã có bằng chứng để bảo vệ

- **Ảnh hưởng của giai đoạn sau cơn.** (đo) Vùng test bắt đầu ngay sau cơn dùng để train. Tỷ lệ giây nền bị đoán dương ở ngưỡng 0,5:

  | Model | 30 phút đầu sau cơn train | Phần còn lại | Tỷ lệ median theo ca |
  |---|---|---|---|
  | CP | 34,2 % | 32,1 % | 1,19 |
  | PS | 10,4 % | 11,8 % | 0,72 |
  | FT300 | 20,0 % | 19,1 % | 1,04 |

  Báo động sai không tập trung ở giai đoạn sau cơn, nên điểm này không làm lệch kết quả.
- **Không rò rỉ theo thời gian.** Train luôn đứng trước test. Bộ chuẩn hóa chỉ được fit trên dữ liệu train. Cặp chb01/chb21 bị loại khỏi nguồn CP và khỏi bước hiệu chỉnh.
- **Cách đếm FA đã sửa.** Cảnh báo dài được tách theo 300 s và có báo cáo số phút báo động sai mỗi giờ.
- **Đã có đối chứng "chỉ thêm dữ liệu đầu vào"** (`mean5`) và ablation từng phần (`stage1`, `stage2`).
- **So sánh cùng mức FA/h** (1 và 2 FA/h), không so ở ngưỡng 0,5 mặc định.

## 4. Việc cần làm (danh sách ngày 15/12)

| Việc | GPU | Khi nào |
|---|---|---|
| So sánh trên tập ca chung; Wilcoxon và bootstrap theo người | Không | Khi có kết quả ablation |
| Bảng ngân sách nhãn; nêu 28 % dữ liệu bị bỏ, ca pilot, cách lấy nền của FT | Không | Khi viết phần Methods |
| Thêm 2 seed cho baseline và V1 | Khoảng 26 giờ | Sau 6 lần chạy hiện tại, nếu còn quota |
| Biến thể CP dùng mọi cơn, PS dùng nền trước cơn đầu, FT lấy nền rải đều | Nhiều | Khi làm bài tạp chí |
