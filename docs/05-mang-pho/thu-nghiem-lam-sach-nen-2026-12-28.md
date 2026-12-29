# Làm sạch nền bệnh nhân

28/12/2026. Mục 1 đến 4 viết **trước khi có số**. Mã: `scripts/spectral/background_study.py`.

## 1. Câu hỏi

Khối nền của ta là trung bình trượt 900 giây, cộng cả cơn và nhiễu vào nền. Làm sạch nền có giúp thêm không, và trần của ý này là bao nhiêu?

## 2. Bài liên quan

- [Bogaarts 2016](https://link.springer.com/article/10.1007/s11517-016-1479-8): 17 bệnh nhân hồi sức có cơn, SVM. Nền trượt không lọc không hơn nền cố định (p = 0,27). Nền có lọc đoạn lạ hơn cả nền cố định (p = 0,015) lẫn nền trượt không lọc (p = 0,0065), AUC tăng ở 13/17 người so với nền không lọc. Ngưỡng lạ: sai số gấp 2 lần mức thường. Bốn người kém đi, phần lớn do phóng điện chu kỳ.
- [NeuroAdapt-Bench 2026](https://arxiv.org/html/2604.16926v3): sửa trọng số mô hình lúc chạy (Tent, SHOT) phần lớn làm giảm AUROC trên CHB-MIT. Đây là lý do thử sửa **đầu vào** thay vì sửa trọng số.
- Khác Bogaarts: ta lọc bằng độ lệch phổ của cả 18 kênh, không cần chuyên gia chọn 3 phút sạch đầu tiên, không cần bộ phát hiện chạy trước, và đo ở mức báo giả/giờ.

## 3. Các bản

Mạng, cách train và số kênh giống `flat` của [vòng trộn kênh](thu-nghiem-tron-kenh-2026-12-28.md). Chỉ đổi cách tính nền.

| Bản | Nền | Để làm gì |
|---|---|---|
| `mean` | Trung bình trượt 900 giây | Mốc, phải trùng `flat` |
| `start` | Trung bình 300 giây đầu mỗi tệp rồi giữ cố định | Có cần nền trượt không |
| `clip` | Mỗi bước cập nhật bị cắt ở 3 độ lệch chuẩn | Nền bền với giá trị lạ |
| `gate` | Bỏ qua giây có độ lệch toàn đầu lớn hơn 2; mở lại sau 300 giây đóng liên tục | **Ý chính**, không cần nhãn |
| `oracle` | Bỏ cơn thật ± 30 giây | **Trần, dùng nhãn thật, không triển khai được** |
| `zscale` | Như `clip`, chia thêm độ lệch chuẩn của từng kênh và dải | Biên độ dao động riêng của người |
| `two` | Thêm nền 120 giây | Hai thang thời gian |

## 4. Quy tắc

- Cách chấm, 23 lượt bỏ từng người, seed 7, 11, 23 và quy tắc nhận giống vòng trộn kênh, so với `mean`.
- `mean` phải trùng `flat` trong 0,3 điểm S. Nếu không, dừng để tìm lỗi.
- `oracle` không tham gia chọn. Nếu `oracle` không hơn `mean` ít nhất 1,5 điểm S chung, kết luận là cơn lẫn vào nền không phải điểm nghẽn trên CHB-MIT.
- Tối đa một bản được mang sang Helsinki, chạy một lần. Không chỉnh ngưỡng lọc để cứu.

## 5. Kết quả trên CHB-MIT

3 seed, 23 người. `mean` trùng tuyệt đối với `flat` (chênh 0,0 ở mọi giây). Số: `results/spectral/background_clean/chb/`.

| Bản | S dev | S xác nhận | S chung | Độ nhạy ở 1 | Báo giả/giờ | AUROC 10 giây |
|---|---:|---:|---:|---:|---:|---:|
| `mean` | 87,8 | 66,0 | 77,4 | 77,5 | 0,97 | 91,1 |
| `start` | **88,1** | **69,1** | **79,0** | **79,7** | 0,96 | 89,5 |
| `clip` | 87,2 | 66,5 | 77,3 | 78,2 | 0,98 | 91,1 |
| `gate` | 86,8 | 67,3 | 77,5 | 79,2 | 0,99 | 90,9 |
| `oracle` (dùng nhãn thật) | 87,2 | 66,1 | 77,1 | 77,0 | 1,00 | **91,9** |
| `zscale` | 86,7 | 66,3 | 77,0 | 77,8 | 0,95 | 88,1 |
| `two` | 86,6 | 64,3 | 76,0 | 76,8 | 0,96 | 90,9 |

| So với `mean` | Chênh S dev | Số seed tăng | Chênh S chung (95%) | Chênh AUROC (95%) | Quy tắc |
|---|---:|---:|---|---|---|
| `start` | +0,3 | 1/3 | +1,6 (−0,7 đến 4,0) | −1,6 (−3,7 đến 0,5) | Không đạt |
| `clip` | −0,6 | 2/3 | −0,1 (−0,9 đến 0,7) | 0,0 (−0,1 đến 0,1) | Không đạt |
| `gate` | −1,0 | 1/3 | +0,1 (−1,2 đến 1,4) | −0,2 (−0,5 đến 0,1) | Không đạt |
| `zscale` | −1,0 | 0/3 | −0,4 (−2,1 đến 1,3) | −3,0 (−6,7 đến 0,7) | Không đạt |
| `two` | −1,2 | 1/3 | −1,4 (−3,6 đến 0,7) | −0,2 (−1,5 đến 1,0) | Không đạt |
| `oracle` (chỉ để biết trần) | −0,6 | 1/3 | −0,2 (−0,7 đến 0,2) | +0,8 (0,2 đến 1,4) | |

**Đọc kết quả**

- **Cơn lẫn vào nền không phải điểm nghẽn trên CHB-MIT.** Bỏ hẳn cơn thật khỏi nền chỉ thêm 0,8 điểm AUROC và không thêm độ nhạy. Vì vậy mọi cách lọc nền đều ít chỗ để cải thiện ở đây.
- Không tái hiện được lợi ích của Bogaarts 2016. Khác biệt có thể do dữ liệu: bệnh nhân hồi sức của họ có trung vị 49 cơn, còn CHB-MIT ít cơn hơn nhiều.
- Nền cố định 300 giây đầu tệp không kém nền trượt. Chưa đủ căn cứ để nói nền trượt là cần thiết.
- Không bản nào được mang sang Helsinki như ứng viên cải tiến.
