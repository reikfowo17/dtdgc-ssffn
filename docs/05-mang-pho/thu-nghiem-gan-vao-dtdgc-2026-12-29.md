# Gắn hai nhánh mới vào DTDGC và các mạng benchmark

29/12/2026. Mục 1 và 2 viết **trước khi có số**. Mã: `scripts/spectral/add_on_study.py`.

## 1. Cách thử

Mục tiêu của bài là cải tiến DTDGC-SSFFN. Ở đây giữ nguyên mạng gốc và gắn thêm hai nhánh của [mạng ba nhánh](thu-nghiem-mang-ba-nhanh-2026-12-29.md): so với nền (`flat`) và lặp lại (`rep`). Gộp bằng trung bình điểm đã chuẩn hóa EWMA, trọng số bằng nhau, không chỉnh gì.

Làm trên **điểm đã lưu**, nên các nhánh được train riêng chứ không train chung. Với mạng phổ, gộp điểm (`three`) và train chung (`tri`) cho kết quả gần nhau: chênh +1,4 trên CHB-MIT và −0,5 trên Helsinki. Hai nhánh mới dùng công thức train của mạng phổ; mạng gốc dùng công thức benchmark.

Hai đối chứng:

- **`net3`**: gộp ba seed của chính mạng gốc, để tách lợi ích do gộp mạng (chỉ khi mạng có đủ 3 seed).
- **`two`**: chỉ gộp hai nhánh mới, không có mạng gốc, để biết mạng gốc còn góp gì không.

## 2. Quy tắc

- **Hai nhánh cải tiến DTDGC** khi `dtdgc_plus` − DTDGC có khoảng 95% trên 0 ở cả hai bộ, và trên CHB-MIT cũng hơn `net3` của DTDGC.
- **Có ích chung** khi S trung bình tăng ở mọi mạng trên cả hai bộ.
- **DTDGC còn góp phần** khi `dtdgc_plus` − `two` dương trên cả hai bộ. Nếu không, phải nói rõ rằng phần tốt đến từ hai nhánh mới.

## 3. Kết quả

S trung bình theo người. Số: `results/spectral/add_on/`. Chỉ gộp hai nhánh mới (`two`) đạt 75,9 trên CHB-MIT và 48,9 trên Helsinki.

**CHB-MIT, 23 người, 3 seed** (DTDGC-Lite không có trong tệp điểm dùng ở đây)

| Mạng gốc | Trước | Sau khi gắn | Chênh (khoảng 95%) | So với gộp 3 seed mạng gốc | So với `two` |
|---|---:|---:|---|---|---|
| **DTDGC** | 70,7 | 77,8 | **+7,1 (1,5 đến 12,7)** | +3,5 (−1,3 đến 8,3) | +1,9 (−1,7 đến 5,4) |
| EEGNet | 72,2 | 77,3 | **+5,0 (0,4 đến 9,7)** | +3,6 (−1,4 đến 8,6) | +1,4 (−2,5 đến 5,3) |
| DeepConvNet | 73,6 | **79,5** | +5,9 (−0,6 đến 12,5) | +6,4 (−0,3 đến 13,1) | +3,6 (−0,1 đến 7,3) |
| TCN | **73,9** | 77,1 | +3,2 (−0,9 đến 7,3) | +3,7 (−1,0 đến 8,4) | +1,2 (−2,3 đến 4,7) |

**Helsinki, 46 bé có cơn**

| Mạng gốc | Seed | Trước | Sau khi gắn | Chênh (khoảng 95%) | So với gộp 3 seed mạng gốc | So với `two` |
|---|---:|---:|---:|---|---|---|
| **DTDGC** | 1 | 34,1 | 48,6 | **+14,5 (6,9 đến 22,2)** | chưa đủ seed | −0,7 (−3,6 đến 2,2) |
| DTDGC-Lite | 3 | 31,2 | 45,9 | **+14,7 (9,8 đến 19,5)** | **+10,9 (4,9 đến 17,0)** | −3,0 (−5,6 đến −0,3) |
| EEGNet | 3 | 31,0 | 49,0 | **+18,0 (8,1 đến 28,0)** | **+16,9 (5,8 đến 28,0)** | +0,2 (−2,4 đến 2,7) |
| DeepConvNet | 2 | 26,4 | 48,8 | **+22,4 (14,0 đến 30,8)** | chưa đủ seed | +0,1 (−3,2 đến 3,5) |
| TCN | 3 | **35,2** | **49,3** | **+14,2 (7,4 đến 20,9)** | **+14,3 (6,7 đến 21,8)** | +0,4 (−3,1 đến 4,0) |

## 4. Đọc kết quả

- **Hai nhánh cải tiến DTDGC: đạt.** Khoảng 95% trên 0 ở cả hai bộ, và trung bình hơn bản gộp ba seed trên CHB-MIT. Phần hơn bản gộp ba seed (+3,5) chưa chắc.
- **Có ích chung: đạt** ở mọi mạng đã thử. Trên CHB-MIT mức tăng của DeepConvNet và TCN chưa chắc.
- **DTDGC còn góp phần: không đạt.** Thêm DTDGC vào hai nhánh mới chỉ tăng 1,9 trên CHB-MIT và giảm 0,7 trên Helsinki. Bài phải nói rõ phần tốt đến chủ yếu từ hai nhánh mới.
- Đây là gộp điểm của các mạng train riêng. Bản cuối phải **train chung** (mục 5), và DTDGC trên Helsinki cần thêm seed 11 và 23.
- CHB-MIT và Helsinki đã dùng khi thiết kế hai nhánh.

## 5. Train chung: cách làm và quy tắc

Viết **trước khi có số**. Mã: `scripts/spectral/joint_study.py`. Chạy trên CPU của Kaggle.

- **`base`**: DTDGC đúng cấu hình benchmark (1.414.821 tham số).
- **`joint`**: DTDGC cộng hai nhánh nền và lặp lại, train cùng lúc. Đầu ra là trung bình ba logit; hàm mất mát là BCE của trung bình cộng BCE trung bình của từng nhánh, giống `tri`.
- Cả hai dùng công thức của DTDGC: 15 epoch, batch 32, Adam 1e-3. Cùng nhãn, cùng seed, cùng cách chia **10 nhóm người**. Benchmark chính bỏ từng người, nên chỉ so `joint` với `base` trong thử nghiệm này.
- Sóng 256 Hz được nội suy từ bản lưu 128 Hz. Tín hiệu đã lọc 0,5–50 Hz nên gần như không mất thông tin.

Quy tắc, chỉ áp dụng khi đủ 3 seed trên cả hai bộ:

- **Train chung cải tiến DTDGC** khi `joint` − `base` có khoảng 95% trên 0 ở cả hai bộ. Nếu chỉ một bộ đạt thì chỉ nêu tên bộ đó.
- So thêm `joint` với `tri` cùng công thức để mô tả, không dùng để quyết định.
- Trước khi đủ 3 seed, chỉ ghi số tạm và không kết luận.

**Số tạm, chưa kết luận (29/12, 17:20):** CHB-MIT seed 7, `base` 69,3, `joint` 75,4, chênh +6,2 (1,5 đến 10,8). Ba lượt Helsinki bị Kaggle cắt ở 12 giờ sau khi xong 8/10 nhóm; hai nhóm còn lại đang chờ chạy bù. Seed 11 (cả hai bộ, riêng `joint` Helsinki đã bị cắt như trên) và seed 23 của Helsinki đang chạy; seed 23 của CHB-MIT đang xếp hàng.
