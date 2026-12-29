# Ba nhánh, chọn bằng người train

29/12/2026. Mục 1 và 2 viết **trước khi có số**. Mã: `scripts/spectral/branch_choice.py`.

## 1. Vì sao thử

Hai bộ cần hai loại thông tin khác nhau (S đã biết trước khi viết trang này):

| Nhánh | Cho mạng thấy gì | CHB-MIT | Helsinki |
|---|---|---:|---:|
| `plain` | Phổ tuyệt đối | 71,8 | 43,2 |
| `flat` | Phổ + thay đổi so với nền của chính người đó | 77,4 | 35,1 |
| `rep` | Phổ + độ lặp lại của dạng sóng | 65,4 | 50,4 |

Người mới không có nhãn, nhưng người train thì có. Vậy có thể chọn nhánh bằng người train. Hai cách:

- **`three`**: trung bình điểm đã chuẩn hóa EWMA của ba nhánh cùng seed. Không có gì để chọn.
- **`chosen`**: với mỗi người test, dùng nhánh có S trung bình cao nhất trên **những người còn lại**. Người test không tham gia việc chọn, giống cách chọn ngưỡng của benchmark.

`plain3` là đối chứng: trung bình ba seed của `plain`, để tách lợi ích do gộp ba mạng.

## 2. Quy tắc

- `three` đạt khi hơn `plain` ít nhất 3 điểm trên **cả hai** bộ và hơn `plain3` trên cả hai bộ.
- `chosen` đạt khi hơn `plain` ít nhất 3 điểm trên cả hai bộ.
- Đây là thử nghiệm **sau khi đã nhìn** từng nhánh trên hai bộ này, nên đạt ở đây chỉ là điều kiện để đi tiếp. Bằng chứng thật phải đến từ Siena, chạy một lần với quy trình giữ nguyên. Trên Siena đã biết `plain` 73,9 và `flat` 71,7; `rep` chưa có số.
- Giới hạn của `chosen`: điểm dùng để chọn của người train lấy từ mạng có thấy nhãn phần đầu của người test. Benchmark chọn ngưỡng cũng như vậy. Nếu đi tiếp phải làm lại kiểu lồng hoàn toàn.

## 3. Kết quả trên CHB-MIT và Helsinki

3 seed. Số: `results/spectral/branch_choice/`.

| Bản | CHB-MIT, S | Helsinki, S |
|---|---:|---:|
| `plain` | 71,8 | 43,2 |
| `plain3` (gộp 3 seed) | 74,2 | 45,0 |
| `flat` | **77,4** | 35,1 |
| `rep` | 65,4 | **50,4** |
| **`three`** | 76,9 | 48,5 |
| `chosen` | **77,4** | **50,4** |

| Phép so | CHB-MIT | Helsinki |
|---|---|---|
| **`three` − `plain`** | **+5,0 (2,0 đến 8,1)** | **+5,4 (1,9 đến 8,8)** |
| **`three` − `plain3`** | **+2,7 (0,1 đến 5,2)** | **+3,6 (0,5 đến 6,7)** |
| `chosen` − `plain` | +5,5 (1,1 đến 10,0) | +7,2 (1,5 đến 12,8) |
| `chosen` − `plain3` | +3,2 (−0,6 đến 6,9) | +5,4 (−0,2 đến 11,0) |

- **`three` đạt cả hai điều kiện** trên hai bộ. Nhánh nền hại Helsinki khi đứng riêng, nhánh lặp lại hại CHB-MIT khi đứng riêng, nhưng gộp lại thì không mất.
- `chosen` cũng đạt, nhưng chỉ là lấy nhánh tốt nhất của từng bộ: mọi người CHB-MIT đều chọn `flat`, mọi bé Helsinki đều chọn `rep`. Với hai bộ đã nhìn trước, phép này không nói thêm gì.
- **Đi tiếp với `three`**, vì không cần chọn và hơn cả đối chứng gộp seed.

## 4. Siena: quy tắc viết trước, chạy một lần

Viết 02:12, trước khi có số `rep` trên Siena. Trang [lặp lại dạng sóng](thu-nghiem-lap-lai-dang-song-2026-12-29.md) chỉ cho chạy Siena nếu `rep` đạt trên CHB-MIT; `rep` đã trượt. Lần chạy này kiểm tra một giả thuyết khác là `three`, không phải `rep`.

- Bỏ từng người, 14 người, 3 seed. `plain` và `flat` dùng điểm đã lưu; chỉ train thêm `rep` với đúng cài đặt cũ. Không đổi trọng số gộp.
- **Phép so chính:** `three` − `plain`.
  - **Lặp lại được:** tăng ở cả 3 seed và khoảng 95% trên 0.
  - **Cùng chiều, chưa chắc:** trung bình tăng và tăng ở ít nhất 2/3 seed.
  - **Không lặp lại:** còn lại.
- **Phép so phụ:** `three` − `plain3`, `three` − EEGNet và TCN của benchmark. Nếu `three` không hơn `plain3` thì phần tăng trên Siena có thể chỉ do gộp mạng.

## 5. Kết quả Siena: cùng chiều, chưa chắc

14 người, 3 seed. Số: `results/spectral/branch_choice/siena/` và `results/spectral/repetition/siena/`. `plain` train lại cho điểm trùng khớp từng giây với lần trước.

| Bản | S | S @1 báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|
| EEGNet (benchmark) | 53,2 | | |
| TCN (benchmark) | 60,1 | | |
| `plain` | 73,9 | 75,4 | 91,0 |
| `plain3` | 77,6 | | |
| `flat` | 71,7 | | |
| `rep` | **78,9** | **79,6** | **92,0** |
| **`three`** | 75,3 | 74,4 | 91,8 |

| Phép so | Từng seed | Chênh S (khoảng 95%) |
|---|---|---|
| **`three` − `plain`** (chính) | 3,9; 2,1; −1,8 | +1,4 (−3,8 đến 6,6) |
| `three` − `plain3` | | −2,2 (−7,6 đến 3,1) |
| **`three` − EEGNet benchmark** | 20,8; 21,9; 23,6 | **+22,1 (3,8 đến 40,4)** |
| **`three` − TCN benchmark** | 19,3; 19,7; 6,6 | **+15,2 (0,5 đến 29,9)** |
| `rep` − `plain`, tham khảo | | +5,0 (−7,2 đến 17,1) |

- Theo quy tắc: **cùng chiều, chưa chắc.** Trên Siena, gộp nhánh không hơn gộp ba seed của mạng phổ, nên chưa xác nhận được lợi ích riêng của ba nhánh.
- `rep` cao nhất trên Siena, trái với CHB-MIT. Khoảng tin cậy rất rộng nên không kết luận.
- **Được viết:** bản ba nhánh hơn mạng phổ trên CHB-MIT và Helsinki; hơn EEGNet và TCN của benchmark trên Helsinki và Siena. **Phải ghi kèm:** hai bộ đầu được dùng khi thiết kế, và bộ thứ ba chưa xác nhận phần tăng so với mạng phổ.
