# Hiệu chỉnh ngưỡng cảnh báo và cách tính FA/h

**1 và 2 FA/h là mục tiêu chọn ngưỡng.** Luôn ghi thêm số báo giả thực đo trên mỗi giờ nền. [Bộ hiệu chỉnh](../../src/benchmark/fa_calibration.py) đọc dự đoán từng giây trong `*_probs.npz` của CP, PS, FT60, FT180 và FT300. Các lượt có logit cho phép tính phần đuôi xác suất chính xác hơn khi xác suất float32 đã làm tròn thành 1.

## Làm trơn nhân quả và gộp cảnh báo

1. Làm trơn: trung bình trượt nhân quả của xác suất cơn trên k giây, k ∈ {1, 5, 10, 20}.
2. Duy trì (persistence): chỉ bật cảnh báo khi giá trị đã làm trơn ≥ ngưỡng θ trong m giây liên tiếp, m ∈ {1, 3, 5, 10}.
3. Hai cảnh báo cách nhau dưới 30 s được gộp làm một (giữ nguyên quy tắc của benchmark).

Ba bước đều được khởi động lại ở mỗi đoạn liên tục (`block_idx`), nên một cảnh báo không bao giờ kéo dài qua ranh giới file hoặc đoạn không có nhãn.

## Chọn tham số trên dự đoán của các fold khác

Hiện chỉ có xác suất của phần test, nên tham số (k, m, θ) **không được chọn trên chính bệnh nhân đang đánh giá**. Thay vào đó dùng cách leave-one-patient-out cho bước chọn tham số:

- Với bệnh nhân p và model M: tìm (k, m, θ) trên các bệnh nhân **khác** p (loại cả người trùng, ví dụ chb01/chb21) sao cho FA/h gộp ≤ B và độ nhạy theo cơn gộp là lớn nhất. Nếu không có cấu hình nào đạt B thì lấy cấu hình có FA/h thấp nhất.
- Áp dụng cấu hình đó cho p. `calibrate()` loại các dòng dự đoán và nhãn của p khỏi lưới dùng để chọn tham số.
- Ba điểm vận hành: B = 1 FA/h, B = 2 FA/h, và "tối ưu Event-F1" (cấu hình có Event-F1 gộp cao nhất trên các bệnh nhân khác).

**Giới hạn của CP và FT:** khi chấm A, lưới có thể dùng dự đoán trên B do mô hình CP của fold B tạo ra. Mô hình đó có thể đã học từ đoạn đầu của A. Vì vậy, loại dòng A khỏi lưới chưa bảo đảm độc lập ở mọi bước. Chưa đo được hướng hay độ lớn ảnh hưởng. Gọi cách hiện tại là *hiệu chỉnh hậu nghiệm trên các fold khác*, tránh gọi là strict nested LOPO.

**Thiết kế xác nhận đề xuất:** giữ A ngoài toàn bộ quy trình. Chia người nguồn thành train và validation trong fold của A. Fit bộ chuẩn hóa và mạng trên train, chọn k, m, θ trên EEG liên tục của validation rồi đóng băng trước khi chấm A. Ghi rõ ngân sách nhãn validation. Dự đoán cũ không đủ để tái tạo thiết kế này. Báo kết quả thành đợt riêng.

## Chỉ số

- Độ nhạy theo cơn, FA/h, độ trễ trung vị: theo quy tắc của benchmark (dung sai 30 s hai phía).
- **Event-F1 kiểu SzCORE** (cài lại theo mô tả của Dan et al., *Epilepsia* 2025): cơn tham chiếu nới thêm 30 s trước onset và 60 s sau offset; cảnh báo cách nhau dưới 90 s được gộp; cảnh báo dài hơn 300 s bị cắt thành nhiều đoạn; một cơn tính là đúng nếu chạm vào bất kỳ cảnh báo nào; precision bằng số cảnh báo chạm vào cơn chia cho tổng số cảnh báo. Đây là bản cài lại, chưa đối chiếu với thư viện `timescoring` chính thức.
- Đường cong tham khảo (*oracle*): độ nhạy lớn nhất ở FA/h ≤ B khi chọn tham số trên toàn bộ các bệnh nhân. Đường này lạc quan và chỉ dùng để so sánh, không phải kết quả chính.

## Chạy

```
python -m src.benchmark.fa_calibration --probs results/original/first_full_run/chb24_s7 --out results/original/first_full_run/chb24_s7/calibration
python -m src.benchmark.fa_calibration --probs results/original/first_full_run/helsinki79_s7 --out results/original/first_full_run/helsinki79_s7/calibration
```

## Kết quả trên baseline (15/12/2026, bản đã sửa)

### Hai lỗi đã sửa so với bản chạy đầu
1. **Cảnh báo kéo dài được tính là 1 cảnh báo sai.** Quy tắc cũ (giống `src/benchmark/window_benchmark.event_metrics`) đếm một cảnh báo kéo dài hàng giờ là 1 FA, và nếu nó chạm vào cơn thì cơn được tính là phát hiện. Ví dụ CP CHB ở điểm mặc định ở trạng thái báo động **38 % thời gian**, có cảnh báo dài 3 giờ; 32 cơn được "phát hiện" chỉ nhờ cảnh báo dài hơn 300 s. Bản sửa: cảnh báo sai dài hơn 300 s được đếm thêm một lần cho mỗi 300 s (giống cách SzCORE cắt sự kiện), và báo cáo thêm **số phút báo động sai mỗi giờ**. Tham số `max_alarm_s=None` giữ lại cách đếm cũ để đối chiếu.
2. **Lưới ngưỡng bị chạm biên:** 19/24 ca CP và 24/24 ca PS (maxF1) chọn ngưỡng lớn nhất 0,9999. Lưới đã được mở rộng đến 0,9999999.

### Bảng CHB-MIT (hiệu chỉnh hậu nghiệm, seed 7)

| Model | Mặc định: Sen / FA/h | Mục tiêu 1: Sen / FA/h | Mục tiêu 2: Sen / FA/h | Event-F1 (gộp / TB theo bệnh nhân) tốt nhất |
|---|---|---|---|---|
| CP | 77,0 / 17,84 | 19,0 / 1,20 | 31,6 / 2,02 | 13,9 / 24,1 |
| PS | 80,5 / 6,90 | **42,0 / 0,98** | 53,4 / 2,17 | 26,2 / 35,4 |
| FT60 | 97,1 / 14,89 | 31,6 / 1,60 | 46,6 / 2,95 | 12,4 / 37,5 |
| FT180 | 91,0 / 8,93 | 51,5 / 1,18 | 60,5 / 2,76 | 22,3 / 37,5 |
| FT300 | 87,9 / 9,56 | **55,2 / 1,13** | **65,5 / 2,44** | 28,6 / 40,5 |

Helsinki: CP 22,2 % / 1,02 FA/h; PS 30,1 % / 1,44 và 45,2 % / 2,01; FT300 24,2 % / 1,14. Bảng đầy đủ: `results/original/first_full_run/{chb24_s7,helsinki79_s7}/calibration/calibration.md`.

### Đánh giá cách hiệu chỉnh
- **Phạm vi:** bảng ngày 15/12 dùng xác suất đã lưu. Các lượt lưu logit về sau dùng lưới `TAILS` trong mã nguồn. Xem [so sánh seed 7](../../results/comparison/chb_reports/ablation_s7.md) khi đối chiếu V1 đủ 24 ca.
- **Mục tiêu tối ưu là tổng gộp**, nên bị chi phối bởi các bản ghi dài (chb04, chb12...). Vì vậy có lúc không giữ được ngân sách: FT60 1,60 FA/h, FT180 2,76 FA/h. Nên báo cáo cả median theo bệnh nhân.
- **Event-F1** là bản cài lại theo mô tả của SzCORE (dung sai 30 s trước / 60 s sau, gộp < 90 s, cắt > 300 s), chưa đối chiếu với thư viện `timescoring`. Bảng có cả bản gộp và bản trung bình theo bệnh nhân, vì chưa xác minh SzCORE dùng cách nào.
- **Giới hạn lớn nhất: xác suất bị bão hòa.** Xác suất được lưu dạng float32 sau softmax, và có nhiều giây đúng bằng 1,0: 3,0 % số giây nền của PS CHB (khoảng 20 giờ) và 4,6 % của PS Helsinki. Không ngưỡng nào phân biệt được các giây này, nên ở Helsinki PS 38/39 ca vẫn chạm biên 0,9999999, và thời gian báo động sai vẫn cao (2,6 phút/giờ). **Cần lưu logit thay cho xác suất** trong các lần chạy sau (V1 đủ ca), và nên thử label smoothing hoặc temperature scaling để model bớt quá tự tin.

### Nhận xét
1. Hậu xử lý đưa được FA/h về khoảng 1–2/giờ mà không train lại, nhưng mất khoảng một nửa độ nhạy. Tốt nhất là FT300 (55 % tại 1,13 FA/h; 66 % tại 2,44 FA/h) và PS (42 % tại 0,98 FA/h).
2. Các con số mặc định trong `summary.json` gốc (ví dụ CP 77 % / 15,4 FA/h) **lạc quan**, do cách đếm cảnh báo dài. Khi viết bài nên dùng cách đếm đã sửa.
3. Ở Helsinki, Event-F1 tốt nhất lại ở ngưỡng thấp (FA/h 10–20), vì cơn sơ sinh dày và dài. Không nên chọn điểm vận hành theo Event-F1 cho dữ liệu sơ sinh; nên báo cáo theo ngân sách FA/h.
4. Pilot V1 (CHB 4 ca): ở điểm mặc định, PS tăng từ 62 % lên 80 % với FA/h gần như không đổi. Nhưng 4 ca quá ít để chọn tham số leave-one-patient-out ổn định. Cần V1 đủ 24 ca, và nên lưu logit.
