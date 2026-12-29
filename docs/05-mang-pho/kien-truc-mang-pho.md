# Kiến trúc mạng phổ một nhánh

**Ứng viên kiến trúc hiện nay là [mạng ba nhánh `tri`](kien-truc-tri.md)**, dựng từ mạng một nhánh mô tả ở trang này.

Cập nhật 29/12/2026. Mã: [bands.py](../../src/spectral/bands.py) và [model.py](../../src/spectral/model.py). Trang này gom thông tin từ bảy thử nghiệm trong thư mục; số liệu đầy đủ nằm ở từng file.

## Ý tưởng

Paper gốc có hai nhánh: sóng thô và phổ. Mạng phổ **chỉ giữ ý phổ nhiều dải tần của từng kênh** và bỏ phần còn lại. Mỗi giây, mạng nhìn khoảng 2,5 giây EEG gần nhất và cho một điểm.

## Từng bước

| Bước | Việc làm | Kích thước ra (mỗi giây) | Tham số |
|---|---|---|---:|
| 1. Đầu vào | EEG 18 kênh lưỡng cực, hạ xuống 128 Hz | 18 kênh | 0 |
| 2. Phổ | Hai cửa sổ Hann 2 giây, lệch nhau 0,5 giây, chỉ dùng quá khứ | 18 × 2 cửa sổ | 0 |
| 3. Dải tần | Năng lượng trung bình trong 10 dải từ 0,5 đến 45 Hz, chia theo độ lệch chuẩn của tập train rồi lấy log | 18 × 10 × 2 | 0 |
| 4. Chuẩn hóa và chiếu | BatchNorm, một lớp tuyến tính **dùng chung cho mọi kênh**, GELU | 18 × 16 | 376 |
| 5. Trộn kênh | Nối thẳng 18 kênh, dropout 0,5, lớp tuyến tính, GELU | 32 | 9.248 |
| 6. Phân loại | Dropout 0,2, lớp tuyến tính | 1 điểm | 33 |

**Tổng: 9.657 tham số.** Điểm số sau đó qua W-EWMA như benchmark chính.

Biên các dải (Hz): 0,5; 2; 4; 6; 8; 10; 13; 17; 23; 30; 45.

## Khối nền bệnh nhân (tùy chọn)

- Nền là trung bình trượt của log năng lượng trong quá khứ, hằng số thời gian 900 giây, không cần nhãn.
- Mạng nhận thêm **phần chênh giữa hiện tại và nền**, nên đầu vào mỗi kênh tăng từ 20 lên 40 số. Tổng là 10.017 tham số.
- Bật bằng `SpectralNet(background=True)`.

## Cách train

- Tối đa 128 giây nền và 128 giây cơn từ mỗi ca nguồn, lấy từ phần trước hết cơn đầu.
- 30 epoch, batch 64, AdamW kèm OneCycle (tốc độ học tối đa 0,002), cross-entropy có trọng số cho lớp cơn.
- Tăng cường dữ liệu: lật ngẫu nhiên kênh trái và phải.
- Seed 7, 11, 23.

## So với paper gốc và Lite

| | Paper gốc | Lite | Mạng phổ |
|---|---|---|---|
| Tham số | 1.414.821 | 372.745 | 9.657 |
| Nhánh sóng thô | Có | Có, ba cỡ kernel | Bỏ |
| Phổ | Wavelet Morlet, 5 dải | Như gốc | Cửa sổ Hann, 10 dải, lấy log |
| Đồ thị giữa kênh | Hai đồ thị cố định | Như gốc | Bỏ, nối thẳng 18 kênh |
| Cổng kênh, cross-attention | Có | Có | Bỏ |
| Tín hiệu nhìn được | 1 giây | 5 giây | Khoảng 2,5 giây |

**Lý do bỏ:** trong khung thử gọn, nhánh sóng thô và đồ thị không cho lợi ích rõ. Đây là bằng chứng trên bản dựng lại gọn với ít nhãn, không phải trên mã DTDGC gốc.

## Kết quả trên người mới

| Phép so | Bộ dữ liệu | Chênh S (khoảng 95%) |
|---|---|---|
| Không nền − EEGNet của benchmark | Helsinki, 46 bé | **+12,2 (2,2 đến 22,1)**, thấy sau khi có số |
| Không nền − EEGNet của benchmark | Siena, 14 người | **+20,7 (5,6 đến 35,8)**, quy tắc viết trước |
| Không nền − EEGNet cùng cách train | Siena | +10,5 (−6,4 đến 27,5), chưa chắc |
| Không nền − EEGNet cùng cách train | Train CHB-MIT, test Siena | −13,2 (−29,2 đến 2,9), chưa chắc |
| Không nền − EEGNet của benchmark | CHB-MIT, 23 người | −0,4 (−8,6 đến 7,9), chưa thấy khác biệt |
| Có nền − không nền | CHB-MIT | **+5,5 (1,1 đến 10,0)**, tính sau khi có số |
| Có nền − EEGNet của benchmark | CHB-MIT | +5,2 (−1,2 đến 11,5), chưa chắc |
| Có nền − không nền | Helsinki | **−8,1 (−13,9 đến −2,3)** |
| Có nền − không nền | Siena | −2,2 (−5,7 đến 1,3), chưa chắc |

Các số CHB-MIT ở bảng này đều chia bỏ từng người, 3 seed. S lần lượt là 71,8 (không nền), 77,4 (có nền) và 72,2 (EEGNet của benchmark). Nguồn: `results/spectral/window_length/chb/`, `results/spectral/channel_mixing/` và `results/comparison/pilots/score_context/`. CHB-MIT đã được dùng để thử nhiều bản, nên khoảng tin cậy ở đây lạc quan.

## Có gì mới, có gì chưa

- **Từng phần đều đã có trước:** năng lượng dải tần theo kênh, so với nền bệnh nhân, lật trái-phải. Xem [rà soát tài liệu](../01-tai-lieu-lien-quan/ra-soat-bai-phat-hien-con-2026-12-27.md).
- **Chưa nên gọi mạng một nhánh này là kiến trúc mới.** Nó là baseline phổ mạnh và là một nhánh của mạng ba nhánh.
- **Được viết:** một mạng phổ 9.657 tham số hơn EEGNet của benchmark ở Helsinki và Siena, ngang ở CHB-MIT.
- **Chưa được viết:** mạng phổ tốt hơn EEGNet nói chung, hoặc khối nền giúp người mới nói chung.

## Hướng cải tiến đã xét

Khối nền giúp ở một bộ và hại ở bộ khác, nên đã xét **một cổng học khi nào nên tin nền**. [Kiểm tra bước 1](thu-nghiem-cong-tin-nen-buoc-1-2026-12-28.md) cho thấy kể cả khi biết trước nên chọn bản nào cho từng người, S chỉ tăng 0,0 điểm trên CHB-MIT và 1,0 trên Helsinki. **Đã dừng, không train.**

Điểm S đang mất chủ yếu ở người có cơn ngắn. [Rà soát tài liệu và kế hoạch](../01-tai-lieu-lien-quan/ra-soat-con-ngan-2026-12-28.md) đề xuất hàm mất mát theo cơn và đầu ra hai nhịp thời gian. [Hàm mất mát theo cơn](thu-nghiem-mat-mat-theo-con-2026-12-28.md) đã thử và **không đạt**: S giảm trên cả CHB-MIT và Helsinki, cơn ngắn không tăng. [Đầu ra hai nhịp](thu-nghiem-hai-nhip-2026-12-28.md) cũng **không đạt**: đo trên điểm đã lưu, S chỉ tăng 1,2 trên CHB-MIT và 0,6 trên Helsinki. **Hướng cơn ngắn đã dừng.**

## Các thử nghiệm nguồn

- [Gắn vào DTDGC](thu-nghiem-gan-vao-dtdgc-2026-12-29.md) · [Nhánh sóng thô](thu-nghiem-nhanh-song-tho-2026-12-29.md) · [Mạng ba nhánh](thu-nghiem-mang-ba-nhanh-2026-12-29.md) · [Gộp và chọn nhánh](thu-nghiem-chon-nhanh-2026-12-29.md) · [Độ lặp lại dạng sóng](thu-nghiem-lap-lai-dang-song-2026-12-29.md) · [Cùng công thức với DTDGC](thu-nghiem-cung-cong-thuc-2026-12-29.md)
- [Đầu ra hai nhịp](thu-nghiem-hai-nhip-2026-12-28.md)
- [Hàm mất mát theo cơn](thu-nghiem-mat-mat-theo-con-2026-12-28.md)
- [Cổng tin nền, bước 1](thu-nghiem-cong-tin-nen-buoc-1-2026-12-28.md)
- [Thử từng khối và ghép mạng](thu-nghiem-tung-khoi-2026-12-27.md)
- [Trộn kênh](thu-nghiem-tron-kenh-2026-12-28.md) · [Làm sạch nền](thu-nghiem-lam-sach-nen-2026-12-28.md) · [Khối nền trên Helsinki](thu-nghiem-helsinki-khoi-nen-2026-12-28.md)
- [Lượng nhãn](thu-nghiem-luong-nhan-2026-12-28.md) · [Siena](thu-nghiem-siena-2026-12-28.md) · [Cửa sổ dài](thu-nghiem-cua-so-dai-2026-12-28.md)
