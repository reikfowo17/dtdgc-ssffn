# Thử cách trộn kênh: đồ thị động, attention và nền bệnh nhân

28/12/2026. Mục 1 đến 4 viết **trước khi có số**. Mã: `scripts/spectral/channel_mixing_study.py`.

## 1. Câu hỏi

Mạng phổ + nền bệnh nhân (`spec_ref_flipaug`) đang nối thẳng 18 kênh. Hỏi:

1. Trộn kênh bằng đồ thị động hoặc attention có hơn nối thẳng không?
2. Nếu có, là nhờ liên hệ giữa các kênh **thay đổi so với nền của chính bệnh nhân**, hay chỉ vì có thêm một lớp trộn?

## 2. Bài liên quan

| Bài | Liên quan thế nào | Khác ta ở đâu |
|---|---|---|
| [Entropy 2026](https://doi.org/10.3390/e28060599) | CHB-MIT, bỏ từng người. Phân biệt lúc cơn với đoạn 600 đến 30 giây trước cơn bằng độ kết hợp giữa 12 kênh; AUC đỉnh 0,749 | Đoạn trước cơn là lớp âm, không phải nền bị trừ đi. Cần nhãn giờ bắt đầu cơn. Không đo báo giả/giờ |
| [MOSAIC 2026](https://arxiv.org/html/2611.09496) | Có trung bình trượt của ma trận kề cho từng bệnh nhân | Dùng để giữ đồ thị ổn định khi huấn luyện, tức kéo **về** nền chứ không đo **độ lệch** khỏi nền; iEEG |
| [RepSPD 2026](https://arxiv.org/html/2602.22981) | Đồ thị động từ tương quan phổ, giữ 3 cạnh mạnh nhất | Không có nền bệnh nhân; không ghi cách tách người, không có báo giả/giờ |
| [DGDCN 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12383979/) | TUSZ, tách người; ma trận kề học bằng attention | Bỏ attention không gian: AUC 88,7 → 88,7 (12 giây), 90,4 → 88,6 (60 giây). Không có nền |
| [Bogaarts 2016](https://link.springer.com/article/10.1007/s11517-016-1479-8) | Trừ nền trượt của bệnh nhân cho đặc trưng từng kênh | Không có liên hệ giữa các kênh |

Trong các bài đọc được, chưa thấy bài nào đưa "liên hệ kênh hiện tại trừ nền nhân quả của chính bệnh nhân" vào bộ phát hiện cơn trên người mới. Điều này không chứng minh là chưa có. Không đọc được toàn văn NDD (medRxiv 2026) và GraphS4mer.

## 3. Các bản

Mọi bản có cùng đầu vào phổ + nền, cùng cách train, cùng lật trái-phải. Chỉ khác bước trộn 18 kênh.

Liên hệ giữa hai kênh: độ kết hợp phổ (coherence) trong 5,5 giây vừa qua, 4 dải 0,5–4, 4–8, 8–13, 13–30 Hz, đổi sang thang Fisher. Nền của liên hệ: trung bình trượt nhân quả 900 giây, tính tới giây trước đó, không cần nhãn, giống nền của phổ.

| Bản | Cách trộn | Để làm gì |
|---|---|---|
| `flat` | Nối thẳng | Mốc |
| `uniform` | Mọi kênh nối đều nhau | Đối chứng: chỉ thêm một lớp trộn |
| `montage` | Hai đồ thị cố định của paper gốc | Đồ thị tĩnh |
| `corr3` | Đồ thị động, mỗi kênh giữ 3 cạnh mạnh nhất | Cách phổ biến trong tài liệu |
| `conn` | Đồ thị động 4 dải, dùng liên hệ hiện tại | Đối chứng cho `conn_rel` |
| `conn_rel` | Như `conn`, dùng liên hệ hiện tại **trừ nền** | **Ý tưởng chính** |
| `strength_rel` | Không đồ thị, chỉ thêm độ lệch liên hệ trung bình của mỗi kênh | Hỏi có cần truyền tin qua đồ thị không |
| `attn` | Một lớp attention giữa 18 kênh | Transformer nhỏ |

## 4. Cách chấm và quy tắc

- CHB-MIT, người mới, bỏ từng người ra (23 lượt), seed 7, 11, 23, giống vòng 5 của [thử từng khối](thu-nghiem-tung-khoi-2026-12-27.md).
- Số chính **S**: trung bình theo người của độ nhạy ở 0,5, 1 và 2 báo giả/giờ sau W-EWMA, ngưỡng lấy từ người khác. Số phụ: AUROC 10 giây.
- **Kiểm tra mã:** `flat` phải ra gần số của `spec_ref_flipaug` ở vòng 5 (S 77,0). Lệch quá 2 điểm thì dừng để tìm lỗi.
- **Nhận một bản** khi so với `flat`: S dev tăng ít nhất 1,5 điểm, tăng ở ít nhất 2/3 seed, AUROC (dev và chung) không giảm quá 0,5 điểm. Ngoài ra S chung phải cao hơn `uniform`.
- **Ý so với nền được ủng hộ** khi `conn_rel` được nhận **và** S chung cao hơn `conn` ở ít nhất 2/3 seed.
- **Chỉ gọi là hơn** khi khoảng tin cậy 95% theo người không chứa 0.
- CHB-MIT đã bị thử hơn 33 bản, nên mọi kết quả ở đây là thăm dò. Bản được nhận mới đem sang Helsinki. Không bản nào đạt thì giữ nối thẳng, không chỉnh thêm để cứu.

## 5. Kết quả

3 seed, 23 người. Kiểm tra mã đạt: `flat` ra S 77,4 (vòng 5 là 77,0). Số: `results/spectral/channel_mixing/`.

| Bản | S dev | S xác nhận | S chung | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `flat` | 87,8 | 66,0 | 77,4 | 77,5 | 0,97 | 91,1 |
| `uniform` | 85,7 | 64,8 | 75,7 | 76,6 | 1,01 | 91,0 |
| `montage` | 87,4 | 67,0 | 77,6 | 79,1 | 0,99 | 91,5 |
| `corr3` | 87,0 | 66,1 | 77,0 | 77,1 | 0,98 | **91,7** |
| `conn` | 86,9 | 67,8 | 77,8 | 79,3 | 0,95 | **91,7** |
| `conn_rel` | 87,0 | 69,0 | 78,4 | 79,0 | 0,97 | 88,8 |
| `strength_rel` | **88,4** | **69,4** | **79,3** | **80,3** | 0,93 | 90,4 |
| `attn` | 86,9 | 66,4 | 77,1 | 79,6 | 0,93 | 90,8 |

| So với `flat` | Chênh S dev | Số seed tăng | Chênh S chung (95%) | Chênh AUROC (95%) | Quy tắc |
|---|---:|---:|---|---|---|
| `uniform` | −2,1 | 0/3 | −1,7 (−3,3 đến −0,1) | −0,1 (−2,0 đến 1,8) | Không đạt |
| `montage` | −0,4 | 1/3 | +0,3 (−1,0 đến 1,6) | +0,4 (−1,1 đến 1,8) | Không đạt |
| `corr3` | −0,8 | 0/3 | −0,3 (−1,5 đến 0,8) | +0,6 (−0,8 đến 1,9) | Không đạt |
| `conn` | −0,9 | 0/3 | +0,4 (−1,6 đến 2,4) | +0,6 (−0,8 đến 2,0) | Không đạt |
| `conn_rel` | −0,8 | 0/3 | +1,1 (−1,3 đến 3,4) | −2,3 (−4,2 đến −0,4) | Không đạt |
| `strength_rel` | +0,6 | 3/3 | +1,9 (−0,5 đến 4,3) | −0,7 (−3,3 đến 2,0) | Không đạt |
| `attn` | −0,9 | 1/3 | −0,3 (−2,2 đến 1,6) | −0,3 (−1,3 đến 0,8) | Không đạt |

## 6. Đọc kết quả

- **Không bản nào được nhận. Giữ nối thẳng 18 kênh.**
- **Đồ thị động không hơn đồ thị cố định hay nối thẳng** trong khung này. `corr3`, `conn` và `attn` đều cách `flat` dưới 0,5 điểm S.
- **Ý đồ thị so với nền không được ủng hộ:** `conn_rel` không đạt và làm AUROC giảm 2,3 điểm.
- `strength_rel` có S chung cao nhất và tăng ở cả 3 seed, nhưng mức tăng ở nhóm dev chỉ 0,6 điểm và khoảng tin cậy chứa 0. Ghi lại như một gợi ý, không phải kết quả.
- Trộn đều mọi kênh (`uniform`) làm kém đi, nên giữ riêng từng vị trí điện cực là có ích.

**Phạm vi.** Kết quả nói về một lớp trộn kênh, nhãn ít (tối đa 128 giây mỗi lớp mỗi ca) và 23 người. Không nói rằng đồ thị động vô ích nói chung: các bài thấy có ích dùng TUSZ với nhiều người hơn và đoạn 12–60 giây.
