# Nested validation: chạy thử và kế hoạch

29/12/2026. Mục 1 đến 3 viết **trước khi có số**. Mã: `scripts/spectral/nested_study.py`.

## 1. Vấn đề cần sửa

Hiện nay ngưỡng của người A được chọn trên những người khác. Nhưng điểm của những người đó đến từ các mạng **đã học một phần dữ liệu của A**. Ngoài ra số epoch và tốc độ học được đặt cố định, không chọn riêng cho từng mạng. [Trang hiệu chỉnh ngưỡng](hieu-chinh-nguong-fa.md) đã ghi giới hạn này, và GVHD cũng yêu cầu sửa.

## 2. Cách làm

Chia người thành G nhóm. Với mỗi cặp nhóm (i, j), train một mạng không thấy cả hai nhóm, rồi chấm điểm cả hai. Với mỗi nhóm i, train thêm một mạng chỉ bỏ nhóm i.

Khi chấm nhóm i:

1. Lấy điểm của mọi nhóm j khác, từ mạng đã bỏ cả i và j. Không điểm nào trong số này dùng dữ liệu của i.
2. Chọn tốc độ học và số epoch có S cao nhất trên các điểm đó.
3. Chọn ngưỡng, độ dài làm mượt và thời gian duy trì trên cùng các điểm đó.
4. Đóng băng tất cả, áp dụng vào mạng chỉ bỏ nhóm i, chấm một lần.

Mỗi mạng (i, j) dùng được cho cả hai chiều, nên cần G(G − 1)/2 + G lần train cho mỗi cấu hình, thay vì G².

Mọi mạng có cùng ngân sách: tốc độ học 3e-4, 1e-3, 3e-3, và số epoch 5, 15, 30, tức 9 cấu hình. Ba mốc epoch lấy từ cùng một lần train.

## 3. Phần chạy thử

- **Dữ liệu:** Siena, 14 người, 7 nhóm, seed 7. Chọn Siena vì nhỏ. Bộ này đã xem trước đó, nên đây không phải lần xác nhận mới.
- **Mạng:** `tri` và EEGNet. DTDGC quá chậm trên CPU nên để cho lượt chạy đủ trên GPU.
- **Bốn cách chấm, trên cùng các mạng:**

| Tên | Tốc độ học, epoch | Ngưỡng |
|---|---|---|
| `now` | Cố định 1e-3, 15 | Như hiện nay |
| `threshold` | Cố định 1e-3, 15 | Nested |
| `full` | Nested | Nested |
| `peek` | Chọn bằng chính kết quả test | Như hiện nay |

- **Câu hỏi:** (1) mã chạy đúng không, (2) mất bao lâu, (3) S thay đổi bao nhiêu khi chuyển từ `now` sang `threshold` và `full`, (4) nhìn trộm test làm S tăng bao nhiêu (`peek` − `full`).
- **Không kết luận mạng nào thắng.** Có 14 người và một seed nên không đủ để so mạng. Kết quả cũng không được dùng để đổi kiến trúc hay công thức train.
- **Sau lượt thử:** dù số ra sao, bảng chính của bài vẫn chuyển sang `full`. Lượt thử chỉ quyết định thời gian và số nhóm cho lượt chạy đủ.

## 4. Kết quả chạy thử

Siena, 14 người, 7 nhóm, seed 7. Mỗi mạng 84 lần train, không lỗi. Số: `results/spectral/nested/siena_trial/`. S tính bằng %; trong ngoặc là khoảng tin cậy 95% theo người.

| Cách chấm | `tri` | EEGNet | `tri` − EEGNet |
|---|---:|---:|---|
| `now` | 69,9 | 54,6 | +15,3 (−4,4 đến 35,0) |
| `threshold` | 70,1 | 57,7 | +12,4 (−7,0 đến 31,8) |
| **`full`** | **77,3** | **63,7** | +13,6 (−0,6 đến 27,9) |
| `peek` | 77,0 | 64,0 | +13,0 (−0,9 đến 26,9) |

- **Ngưỡng kiểu cũ không làm S cao giả trong lượt này.** Chuyển sang ngưỡng nested: `tri` +0,2 (−2,0 đến 2,4), EEGNet +3,1 (−0,1 đến 6,2).
- **Chọn công thức train riêng làm S tăng ở cả hai mạng:** `full` − `now` là +7,3 (0,5 đến 14,2) với `tri` và +9,0 (−5,4 đến 23,4) với EEGNet. Công thức cố định đang bất lợi cho cả hai.
- **`peek` và `full` gần bằng nhau** (−0,2 và +0,4), nên ở đây việc chọn 1 trong 9 cấu hình bằng test không cho lợi thế rõ.
- **Lưới cấu hình còn hẹp.** Mọi nhóm của cả hai mạng đều chọn 3e-3, là tốc độ học cao nhất trong lưới, và phần lớn chọn 30 epoch, là mốc dài nhất. Lượt chạy đủ phải mở rộng lưới.
- **Không kết luận mạng nào thắng**, đúng như mục 3: một seed, 14 người, khoảng tin cậy còn chứa 0.
- **Nested không sửa được mọi thứ.** Nó loại rò rỉ khi chọn ngưỡng và công thức. Kiến trúc `tri` vẫn được chọn sau nhiều lần xem CHB-MIT và Helsinki, nên vẫn cần một bộ chưa xem.

## 5. Kế hoạch chạy đủ

Duyệt chiều 29/12/2026. Lưới và cách chạy các seed được chốt trước khi có số nào của lượt đủ.

- **Bộ dữ liệu:** CHB-MIT và Helsinki, 7 nhóm, seed 7, 11, 23.
- **Mạng:** `tri`, EEGNet, DeepConvNet, TCN, DTDGC, cùng một lưới.
- **Lưới:** tốc độ học 1e-3, 3e-3, 1e-2; epoch 15, 30, 60. Vẫn 9 cấu hình như lượt thử, nhưng dời lên vì lượt thử chạm biên trên. Bỏ 3e-4 vì không nhóm nào chọn, bỏ mốc 5 epoch để giữ thời gian chấm. Lưới này khóa trước khi chạy.
- **Seed:** seed 7 chạy cả lưới và chọn cấu hình cho từng nhóm. Seed 11 và 23 dùng lại cấu hình đã chọn của nhóm đó, nhưng train lại và chọn ngưỡng lại. Cấu hình của một nhóm chỉ được chọn từ mạng chưa thấy nhóm đó, nên vẫn không nhìn test.
- **Số chính:** `full`, S trung bình theo người. So `tri` với từng mạng bằng khoảng tin cậy t theo người, hiệu chỉnh Holm cho bốn phép so trên mỗi bộ.
- **Được viết "`tri` hơn X":** khi khoảng tin cậy đã hiệu chỉnh nằm trên 0 trên bộ đó và cả ba seed cùng dấu. Nếu không, viết "chưa phân biệt được".
- **Kết quả nào cũng báo**, kể cả khi `tri` mất lợi thế +7,0 và +10,0 hiện có.

Thời gian đo ở lượt thử, 4 luồng CPU, 141 giờ EEG: `tri` 15 phút cho cả lưới; EEGNet 1,3 đến 1,8 giờ cho mỗi tốc độ học, phần lớn là chấm EEG liên tục. CHB-MIT có 692 giờ phải chấm, nên EEGNet, DeepConvNet và TCN cần tách nhiều lượt. DTDGC phải dùng GPU, và cần đo một cặp nhóm trước khi biết có đủ quota không.

**DTDGC trên GPU (thêm tối 29/12, trước khi có số):** `nested_study.py --names dtdgc --device cuda`. Mạng, lưới, cách chia và cách chấm giữ như trên; chỉ đổi thiết bị. `--hours` đặt mốc giờ không bắt đầu cặp nhóm mới, để lượt chạy kết thúc trước giới hạn 12 giờ của Kaggle.

Đo trên RTX 3050: train khoảng 750 cửa sổ/giây, chấm khoảng 2.600 cửa sổ/giây. Nếu mỗi GPU T4 nhanh tương đương, cả lưới cần khoảng 10 giờ quota cho Helsinki và 12 giờ cho CHB-MIT (máy có hai T4). Đây là ước lượng; Helsinki chạy trước để lấy số thật.

## 6. Lượt đủ: số tạm

Cập nhật 22:20 ngày 29/12. Mới có `tri`, seed 7. Số: `results/spectral/nested/{chb,helsinki}/`.

| Cách chấm | CHB-MIT, 23 người | Helsinki, 46 bé có cơn |
|---|---:|---:|
| `now` | 73,6 | 42,3 |
| `threshold` | 72,5 | 43,1 |
| **`full`** | **74,4** | **43,1** |
| `peek` | 75,6 | 50,2 |

- **S trung bình của `tri` không giảm khi chấm chặt hơn** trên cả hai bộ. Trên Helsinki, `full` − `now` là +0,9 (−2,4 đến 4,1).
- **Chọn cấu hình bằng test có thể làm đẹp số:** trên Helsinki, `peek` − `full` là +7,1 (1,4 đến 12,8). Trên CHB-MIT chênh lệch chỉ 1,2 điểm. Vì vậy không được lấy cấu hình tốt nhất trên test làm số chính.
- Lưới vẫn khóa như mục 5, không chỉnh theo bảng này.
- **Chưa so được với mạng nào:** EEGNet, DeepConvNet, TCN và DTDGC chưa có điểm nested trên hai bộ này.
