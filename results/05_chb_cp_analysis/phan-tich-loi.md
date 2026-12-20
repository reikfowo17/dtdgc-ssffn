# Những cơn nào bị bỏ sót và vì sao?

19/12/2026 · [Số liệu và nguồn 13 lượt](README.md) · [Đánh giá kiến trúc](kien-truc.md)

## Đối chiếu từng cơn ở mục tiêu 1 FA/h

**108/174 cơn không được lượt nào trong 13 lượt phát hiện.** Có 66 cơn được ít nhất một lượt phát hiện, trong đó 18 cơn được cả 13 lượt phát hiện. Đây là kết quả tại các ngưỡng đã chọn, không phải giới hạn của mô hình ở mọi ngưỡng.

Với từng ca, đối chiếu nhãn và thời gian trước khi ghép cơn. Dùng `Case.score_stream` với `smooth_s`, `persist_s`, `tail` của từng fold. Gộp cảnh báo cách nhau dưới 30 giây, kiểm tra giao với từng cơn nới ±30 giây rồi cộng số lượt phát hiện trên cùng cơn. Tổng theo lượt phải khớp `detected` của [bộ chấm](../../src/fa_calibration.py#L90).

| Phạm vi | Số cơn bị cả 13 lượt bỏ sót |
|---|---:|
| Toàn bộ cơn của chb06, chb12, chb14, chb16, chb20 | 9 + 39 + 7 + 9 + 7 = 71 |
| chb15 và chb13 | 18 + 9 = 27 |
| chb21, chb23, chb24, chb18 | 3 + 3 + 3 + 1 = 10 |

Các cơn bị bỏ sót có độ dài trung vị 32 giây, so với 69,5 giây ở nhóm từng được phát hiện. Thời lượng và bệnh nhân có thể cùng ảnh hưởng. Bảng dưới dùng seed 7 và giữ nguyên luật chấm.

| Mô hình | Dưới 30 giây | Từ 30 giây | FA/h |
|---|---:|---:|---:|
| Original | 0/60 | 33/114 | 1,200 |
| Mean5 | 4/60 | 36/114 | 1,236 |
| V1 Full | 2/60 | 43/114 | 1,152 |
| EEGNet | 1/60 | 41/114 | 1,275 |

Original và V1 cùng phát hiện 29 cơn. V1 bắt thêm 16 nhưng mất 4 cơn so với Original. Khi bỏ dung sai ±30 giây và giữ nguyên cảnh báo, V1 còn 44/174 ở 1,155 FA/h, Original vẫn 33/174 ở 1,200 FA/h.

## Sáu người bị bốn mô hình seed 7 trong bảng trên bỏ sót hoàn toàn

Phân nhóm hậu nghiệm để tìm lỗi. Sáu người này có 90 cơn và 174,65 giờ nền. Dùng `CP_logit` cho AP và trung vị logit, `models.CP.window.auc` cho AUROC của V1 Full.

| Ca | Cơn | Trung vị (s) | AUROC % | AP % | Logit nền / cơn, trung vị |
|---|---:|---:|---:|---:|---:|
| chb06 | 9 | 15 | 68,0 | 0,12 | −5,47 / −0,97 |
| chb12 | 39 | 32 | 49,8 | 1,75 | −7,93 / −7,92 |
| chb14 | 7 | 20 | 23,9 | 0,11 | −5,76 / −9,02 |
| chb15 | 19 | 71 | 68,7 | 3,53 | −8,35 / −7,07 |
| chb16 | 9 | 8 | 75,7 | 0,75 | −8,38 / −4,42 |
| chb20 | 7 | 38 | 76,5 | 16,57 | −8,05 / −5,40 |

Ở `chb12`, AP gần tỷ lệ giây ictal 1,69%. Ở `chb14`, điểm ictal có xu hướng thấp hơn nền. Cần kiểm tra tín hiệu và nhãn trước khi giải thích nguyên nhân. Ở `chb20`, V1 phát hiện 5/7 cơn mặc định nhưng 0/7 sau hiệu chỉnh. Tính trong đúng thời gian cơn của sáu người, 22/90 cơn có ít nhất một giây vượt ngưỡng riêng trước làm trơn, 0/90 sau làm trơn ngay cả trước bước yêu cầu duy trì.

Ở `chb15`, V1 CP bắt 0/19 tại 0,058 FA/h. FT60, FT180 và FT300 lần lượt bắt 10, 17 và 18 cơn tại 1,018, 1,658 và 2,007 FA/h. Tinh chỉnh và mức báo giả cùng thay đổi.

## Thử thay đổi luật cảnh báo trên prediction V1 seed 7

Giữ ngưỡng riêng của từng fold ở mục tiêu 1 cho bốn hàng đầu. Mỗi biến thể thay đổi trực tiếp từ hàng đầu. Hàng cuối dùng mặc định chung 10 giây, duy trì 1 giây, ngưỡng 0,5. Các thử nghiệm này dùng lại test để chẩn đoán, không dùng để chọn cấu hình công bố.

| Quy tắc | Cơn /174 | FA/h | Trễ (s) | Sáu người: cơn /90 | Sáu người: FA/h |
|---|---:|---:|---:|---:|---:|
| Đã hiệu chỉnh | 45 | 1,152 | 37 | 0 | 0,052 |
| Duy trì 1 giây | 51 | 1,580 | 30 | 0 | 0,172 |
| Làm trơn tối đa 5 giây | 60 | 2,385 | 13,5 | 0 | 1,368 |
| Cả hai còn 1 giây | 110 | 14,828 | 3,5 | 33 | 17,916 |
| Mặc định chung | 99 | 11,351 | 6 | 26 | 13,902 |

Đếm trong cơn cho 22 đỉnh vượt ngưỡng, còn luật chấm với dung sai và gộp cảnh báo cho 33 cơn khi cả hai độ dài là 1 giây. Hai phép đếm có phạm vi thời gian khác nhau.

**Báo giả tập trung ở ba người.** Ở hàng đầu, `chb05` có 341, `chb09` có 232 và `chb04` có 160 báo giả. Tổng 733/794 báo giả trên 217,69/689,19 giờ nền. Riêng `chb05` bắt đủ 4/4 nhưng có 10,11 FA/h. Trung vị FA/h trên 24 mã ca chỉ 0,067.

**Vì sao có hai số ở mặc định?** [event_metrics](../../src/window_benchmark.py#L133) đếm một báo động dài là một sự kiện. [Case.evaluate](../../src/fa_calibration.py#L103) chia cảnh báo thành đoạn tối đa 300 giây trước khi đếm báo giả. Đã kiểm tra V1 ở cả 24 ca: tắt chia đoạn khớp 7.276 báo giả, bật lên thành 7.823. Cả hai phát hiện 99/174 cơn, tương ứng 10,557 và 11,351 FA/h.

## Độ bền trước nhiễu

Trung bình AUROC trên 24 mã ca. Cột clean tính theo %, các cột còn lại là thay đổi theo điểm phần trăm so với clean cùng lượt. Lấy `models.CP.robustness` từ JSON cho bốn mức mạnh nhất trong 16 điều kiện nhiễu. [Tập con](../../src/clean_benchmark.py#L323) gồm toàn bộ mốc ictal và tối đa 2.000 mốc nền mỗi ca. [Nhiễu](../../src/window_benchmark.py#L183) áp dụng từng giây cả trong cửa sổ 5 giây. Mất kênh ngẫu nhiên từng giây khác với hỏng cố định một điện cực suốt bản ghi. Chưa đánh giá báo giả liên tục dưới nhiễu.

| Mô hình | Seed | Clean | Gaussian 0 dB | EMG 0 dB | Mất 8 kênh | Motion 20 |
|---|---:|---:|---:|---:|---:|---:|
| Original | 7 | 78,95 | +0,19 | +0,27 | −7,30 | −5,41 |
| Original | 11 | 80,60 | −0,50 | +0,70 | −5,96 | −5,50 |
| Original | 23 | 78,53 | +0,43 | −8,78 | −3,39 | −4,13 |
| Mean5 | 7 | 80,20 | −0,60 | −1,41 | −1,87 | −4,31 |
| Channel Conv | 7 | 79,70 | −5,15 | −9,15 | −9,62 | −10,11 |
| V1 Full | 7 | 81,88 | −1,53 | +0,03 | −2,85 | −6,46 |
| EEGNet | 7 | 84,35 | −0,80 | +0,14 | −3,83 | −4,84 |
| EEGNet | 11 | 83,89 | −1,38 | −1,16 | −3,60 | −3,38 |
| EEGNet | 23 | 84,46 | −0,39 | −0,41 | −2,90 | −3,33 |
| DeepConvNet | 11 | 81,27 | +1,50 | +0,11 | −2,92 | −0,60 |
| DeepConvNet | 23 | 81,57 | −0,86 | −2,06 | −2,75 | −1,92 |
| TCN | 11 | 84,08 | −1,37 | +0,83 | −5,48 | −3,92 |
| TCN | 23 | 83,26 | −1,44 | +0,25 | −3,95 | −3,83 |
