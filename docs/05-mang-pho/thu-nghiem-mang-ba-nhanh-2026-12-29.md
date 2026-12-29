# Một mạng ba nhánh

**Tóm tắt:** một mạng 29.547 tham số nhìn ba loại thông tin (phổ, thay đổi so với nền của người bệnh, độ lặp lại của dạng sóng) hơn DTDGC trên người mới ở cả CHB-MIT (+7,0) và Helsinki (+10,0, một seed) khi train cùng công thức. Siena chưa xác nhận phần hơn so với mạng phổ. Chi tiết ở mục 3, 6, 7 và 8.

29/12/2026. Mục 1 và 2 viết **trước khi có số**. Mã: `scripts/spectral/three_branch_study.py`; mạng và đặc trưng nằm ở `src/spectral/`. Mô tả kiến trúc: [kien-truc-tri.md](kien-truc-tri.md).

## 1. Các bản

[Gộp điểm ba nhánh](thu-nghiem-chon-nhanh-2026-12-29.md) tăng trên cả CHB-MIT và Helsinki, nhưng đó là ba mạng train riêng. Ở đây đưa vào **một mạng**, một lần train.

| Bản | Cấu trúc | Để làm gì |
|---|---|---|
| **`tri`** | Ba nhánh (phổ; phổ + so với nền; phổ + lặp lại), mỗi nhánh ra một logit, mạng trả về trung bình ba logit | **Bản chính** |
| `tri_plain` | Cùng cấu trúc, cả ba nhánh chỉ nhận phổ | Đối chứng: lợi ích có phải chỉ do ba nhánh không |
| `wide` | Một nhánh nhận tất cả đặc trưng ghép lại | Đối chứng: có cần tách nhánh không |

Hàm mất mát của `tri` và `tri_plain`: BCE của logit trung bình cộng trung bình BCE của ba nhánh, để nhánh nào cũng phải tự phát hiện được cơn. Còn lại giữ như mạng phổ: 30 epoch, cùng nhãn 128 giây, seed 7, 11, 23; CHB-MIT bỏ từng người, Helsinki 10 nhóm bé.

## 2. Quy tắc

`tri` được chọn làm kiến trúc khi, trên **cả hai** bộ:

1. S hơn `plain` và khoảng 95% trên 0;
2. S trung bình hơn `tri_plain`;
3. S không thấp hơn bản gộp điểm `three` quá 2 điểm.

Nếu `wide` ngang hoặc hơn `tri` trên cả hai bộ thì chọn `wide`, vì đơn giản hơn. Không chỉnh trọng số nhánh hay trọng số mất mát sau khi thấy số.

## 3. Kết quả

3 seed. Số: `results/spectral/three_branch/`.

| Bản | Tham số | CHB-MIT: S | AUROC | Helsinki: S | AUROC |
|---|---:|---:|---:|---:|---:|
| `plain` | 9.657 | 71,8 | 86,8 | 43,2 | 71,3 |
| `tri_plain` | 28.971 | 71,3 | 87,1 | 41,9 | 71,4 |
| `wide` | 10.233 | **78,5** | **91,1** | 46,2 | 76,9 |
| **`tri`** | 29.547 | 78,3 | 89,2 | **48,1** | **77,1** |
| `three` (gộp điểm ba mạng) | | 76,9 | 89,0 | 48,5 | 76,3 |

| Phép so | CHB-MIT | Helsinki |
|---|---|---|
| **`tri` − `plain`** | **+6,5 (2,5 đến 10,4)** | **+4,9 (0,5 đến 9,3)** |
| **`tri` − `tri_plain`** | **+6,9 (2,2 đến 11,7)** | **+6,2 (1,3 đến 11,0)** |
| `tri` − `three` | +1,4 (−0,5 đến 3,3) | −0,5 (−3,2 đến 2,2) |
| `tri` − `wide` | −0,2 (−2,7 đến 2,2) | +1,8 (−2,3 đến 5,9) |
| `wide` − `plain` | +6,7 (1,6 đến 11,7) | +3,0 (−2,3 đến 8,3) |

- **`tri` đạt cả ba điều kiện trên cả hai bộ, nên được chọn làm kiến trúc.**
- Ba nhánh giống nhau không giúp gì. Lợi ích đến từ việc mỗi nhánh thấy một loại thông tin khác.
- `wide` ngang `tri` trên CHB-MIT, thấp hơn trên Helsinki, và chưa phép nào phân biệt được hai bản. Tức là **ba loại thông tin** mới là phần chính; tách nhánh chỉ là lựa chọn có lý, chưa chứng minh được là cần.
- Hai bộ này đã dùng khi thiết kế. Bản gộp điểm trên Siena chỉ cùng chiều, chưa chắc.

## 4. Hai lần chạy tiếp, quy tắc viết trước

Viết 02:45.

**Cùng công thức train với DTDGC** (`--recipe bench`): 15 epoch, batch 32, Adam 1e-3, không trọng số lớp, không lật, không cắt gradient, bỏ từng người trên cả hai bộ, 3 seed.

- Số chính: `tri` − DTDGC. CHB-MIT 3 seed; Helsinki seed 7, vì DTDGC mới có seed này.
- **Hơn DTDGC nhờ kiến trúc** khi khoảng 95% trên 0 ở cả hai bộ. Nếu chỉ ở một bộ thì phải nêu tên bộ đó.
- Đây là một phép so mới, không thay kết quả "chưa kết luận" của [mạng phổ](thu-nghiem-cung-cong-thuc-2026-12-29.md).

**Siena, `tri` và `tri_plain`, công thức mạng phổ:** kiến trúc đã khóa, kết quả không đổi lựa chọn nào. Đây là lần nhìn Siena thứ hai trong đêm sau `three`, nên chỉ là bằng chứng phụ. Lặp lại được khi `tri` − `plain` tăng ở cả 3 seed và khoảng 95% trên 0.

## 5. Bỏ từng loại thông tin, viết trước khi có số

Cho bảng ablation của bài báo. Kiến trúc đã chọn là `tri`; các bản dưới đây **không** dùng để chọn lại.

| Bản | Các nhánh còn lại |
|---|---|
| `no_change` | phổ; phổ + lặp lại |
| `no_rep` | phổ; phổ + so với nền |
| `no_power` | chỉ so với nền; chỉ lặp lại |

Mong đợi: bỏ nhánh so với nền làm giảm CHB-MIT, bỏ nhánh lặp lại làm giảm Helsinki. Nếu không thấy vậy thì phải bỏ lời giải thích "mỗi bộ cần một loại thông tin".

## 6. Siena: cùng chiều, chưa chắc

14 người, 3 seed. Số: `results/spectral/three_branch/siena/`.

| Phép so | Từng seed | Chênh S (khoảng 95%) |
|---|---|---|
| **`tri` (75,1) − `plain` (73,9)** | 1,4; 1,9; 0,3 | +1,2 (−10,8 đến 13,2) |
| `tri` − `tri_plain` (72,7) | 7,3; 0,4; −0,4 | +2,5 (−9,4 đến 14,4) |
| `tri` − EEGNet benchmark (53,2) | 18,3; 21,8; 25,7 | +21,9 (−1,2 đến 45,1) |
| `tri` − TCN benchmark (60,1) | 16,8; 19,6; 8,7 | +15,0 (−4,6 đến 34,7) |

**Chưa lặp lại được** theo quy tắc: tăng ở cả 3 seed nhưng rất ít, và khoảng tin cậy chứa 0. Siena chỉ có 14 người nên không phân biệt được "không có lợi" với "lợi nhỏ".

## 7. Cùng công thức train với DTDGC: đạt

3 seed, bỏ từng người trên cả hai bộ. Số: `results/spectral/matched_recipe/` (`tribench`).

| Mạng | CHB-MIT, S | Helsinki, S | Helsinki, seed 7 |
|---|---:|---:|---:|
| DTDGC | 70,7 | | 34,1 |
| Mạng phổ | 71,8 | 40,4 | 41,0 |
| **`tri`** | **77,6** | **45,0** | **44,1** |

| Phép so | CHB-MIT | Helsinki |
|---|---|---|
| **`tri` − DTDGC** | **+7,0 (0,6 đến 13,3)**; từng seed 7,9; 4,1; 9,0 | **+10,0 (1,4 đến 18,6)**, seed 7 |
| `tri` − mạng phổ | **+5,8 (1,3 đến 10,4)** | +4,6 (−0,2 đến 9,5) |
| `tri` − DTDGC-Lite | **+17,1 (5,6 đến 28,7)** | **+13,8 (7,9 đến 19,7)** |
| `tri` − EEGNet | +5,4 (−0,9 đến 11,8) | **+14,0 (3,6 đến 24,5)** |
| `tri` − DeepConvNet | +4,1 (−2,9 đến 11,1) | **+19,4 (9,9 đến 28,9)**, 2 seed |
| `tri` − TCN | +3,7 (−2,5 đến 10,0) | **+9,9 (1,4 đến 18,4)** |

- **Theo quy tắc: `tri` hơn DTDGC nhờ kiến trúc, trên cả hai bộ.** Trên Helsinki mới có một seed của DTDGC.
- Trên CHB-MIT, `tri` cao nhất nhưng **chưa** hơn chắc EEGNet, DeepConvNet và TCN.
- Hai bộ này đã dùng khi thiết kế, nên khoảng tin cậy lạc quan. Siena chưa xác nhận phần hơn so với mạng phổ.
- Các khoảng tin cậy chưa hiệu chỉnh cho việc so nhiều lần.

## 8. Kết quả bỏ từng loại thông tin

Công thức mạng phổ, 3 seed. Số: `results/spectral/three_branch/`.

| Bản | CHB-MIT, S | So với `tri` | Helsinki, S | So với `tri` |
|---|---:|---|---:|---|
| `tri` | 78,3 | | 48,1 | |
| `no_change` | 71,2 | **−7,0 (−12,5 đến −1,6)** | **49,1** | +1,0 (−2,5 đến 4,6) |
| `no_rep` | 77,1 | −1,2 (−3,5 đến 1,1) | 37,6 | **−10,5 (−16,8 đến −4,1)** |
| `no_power` | **78,6** | +0,3 (−2,8 đến 3,5) | 48,2 | +0,2 (−5,0 đến 5,3) |

- Đúng như mong đợi: CHB-MIT cần nhánh **so với nền**, Helsinki cần nhánh **lặp lại**.
- Nhánh **phổ tuyệt đối chưa cho thấy ích lợi** trên bộ nào. Hai nhánh còn lại gần như không phụ thuộc biên độ của từng người. Bản `no_power` nhỏ hơn và gọn ý hơn, nhưng quy tắc mục 5 không cho đổi lựa chọn bằng bảng này. Muốn chuyển sang bản hai nhánh thì phải viết quy tắc mới và kiểm tra trên bộ chưa xem.

## 9. Đường FROC

Bảng mô tả, không có quy tắc đi kèm. `tri` train theo công thức của DTDGC. Độ nhạy trung bình theo người (%); trong ngoặc là báo giả/giờ thật sự đo được. Ngưỡng của mỗi người lấy từ những người khác. Mã: `scripts/spectral/froc_report.py`; số: `results/spectral/froc/`.

**CHB-MIT, 23 người, 3 seed**

| Mạng | 0,25 | 0,5 | 1 | 2 | 4 |
|---|---:|---:|---:|---:|---:|
| DTDGC | 56,4 (0,30) | 63,0 (0,50) | 72,0 (0,97) | 77,0 (1,79) | 83,1 (3,52) |
| EEGNet | 61,8 (0,31) | 65,9 (0,56) | 71,9 (1,04) | 78,8 (2,05) | 83,8 (3,67) |
| DeepConvNet | 60,1 (0,28) | 67,8 (0,52) | 74,3 (1,05) | 78,7 (1,89) | 84,7 (3,74) |
| TCN | **65,8** (0,29) | 70,5 (0,53) | 73,7 (1,02) | 77,6 (2,01) | 81,9 (3,85) |
| `tri` | 59,1 (0,26) | **71,2** (0,51) | **78,2** (1,02) | **83,4** (1,94) | **86,9** (3,67) |

**Helsinki, 46 bé có cơn, 3 seed (DTDGC 1 seed, DeepConvNet 2 seed)**

| Mạng | 0,25 | 0,5 | 1 | 2 | 4 |
|---|---:|---:|---:|---:|---:|
| DTDGC | 22,4 (0,20) | 28,7 (0,45) | 35,4 (1,00) | 38,2 (1,60) | 50,3 (3,46) |
| DTDGC-Lite | 16,3 (0,21) | 24,2 (0,42) | 31,4 (0,88) | 38,2 (1,71) | 49,5 (3,67) |
| EEGNet | 26,3 (0,29) | 26,0 (0,51) | 32,0 (0,89) | 35,0 (2,02) | 36,9 (3,69) |
| DeepConvNet | 16,8 (0,28) | 19,3 (0,80) | 23,0 (0,86) | 36,8 (1,77) | 42,5 (4,07) |
| TCN | 22,7 (0,25) | 30,2 (0,49) | 36,5 (0,94) | 38,8 (2,07) | 42,1 (3,82) |
| `tri` | **30,1** (0,28) | **37,0** (0,53) | **46,1** (1,00) | **52,1** (1,88) | **60,3** (3,80) |

`tri` cao nhất ở mọi mức, trừ mức 0,25 báo giả/giờ trên CHB-MIT, nơi TCN cao hơn.

## 10. Chi phí tính toán

Đo trên một luồng CPU của máy cá nhân, trung vị của ba lần chạy, đơn vị mili giây cho mỗi giây EEG 18 kênh. Số của `tri` đã tính cả bước trích phổ và độ lặp lại; chưa tính cập nhật nền, là một phép trung bình trượt. Mã: `scripts/spectral/cost_report.py`.

| Mạng | Tham số | Từng giây một | Gộp 64 giây |
|---|---:|---:|---:|
| **`tri`** | 29.547 | 15,3 | 2,1 |
| DTDGC | 1.414.821 | 11,9 | 14,1 |
| EEGNet | 1.650 | 0,7 | 0,5 |
| DeepConvNet | 275.577 | 1,0 | 0,8 |
| TCN | 150.978 | 4,4 | 1,2 |

- `tri` ít tham số hơn DTDGC khoảng 48 lần. Khi chạy từng giây một, `tri` **chậm hơn một chút** (15,3 so với 11,9), vì phần lớn thời gian của `tri` nằm ở bước tính độ lặp lại. Không nên viết là `tri` nhanh hơn trong giám sát trực tiếp.
- Cả hai chỉ dùng khoảng 1–2% thời gian thực trên một luồng CPU.

## 11. `tri` còn yếu ở đâu

`tri` train theo công thức của DTDGC, S trung bình qua ba mức báo giả.

- **CHB-MIT, 3 seed:** ba người chb06, chb14 và chb13 có S lần lượt là 0, 0 và 11, chiếm hơn một nửa phần S còn thiếu. DTDGC cũng gần như bỏ sót họ (5, 0 và 15). Đây là nhóm cơn ngắn; hai hướng sửa trước đó ([hàm mất mát theo cơn](thu-nghiem-mat-mat-theo-con-2026-12-28.md), [đầu ra hai nhịp](thu-nghiem-hai-nhip-2026-12-28.md)) đều không đạt. Người tăng nhiều nhất so với DTDGC là chb12 (6 → 54) và chb20 (49 → 94).
- **Helsinki, seed 7:** 8 trong 46 bé có S bằng 0. Bên cạnh nhiều bé tăng, có bé giảm mạnh so với DTDGC: eeg54 (83 → 27) và eeg41 (47 → 17). Số này chỉ từ một seed.

## 12. Tính mới

Tìm thêm bốn lượt ngày 29/12 (nhịp lặp, so với nền, nhiều lứa tuổi, khớp mẫu trong mạng). Chưa thấy **mạng học được** nào ghép ba loại thông tin này, nhưng tìm bằng công cụ chung không chứng minh được là chưa có. Các thuật toán cổ điển đã ghép nền với nhịp lặp, xem [đối chiếu tối 29/12](../01-tai-lieu-lien-quan/tinh-moi-va-muc-tieu-cua-tri-2026-12-29.md). Đã [đọc kỹ hai bài gần hướng](../01-tai-lieu-lien-quan/doc-ky-hai-bai-gan-huong-2026-12-29.md): DA-STNet 2026 không có khối so với nền hay đo lặp lại, nên không trùng. Bài UCC 2023 mới đọc được tóm tắt.

Không viết "lần đầu dùng độ lặp lại" hay "lần đầu so với nền": cả hai ý đều đã có từ trước. Không viết "đầu tiên cho nhiều lứa tuổi": bài UCC đã nhận điều đó.
