# Đọc kỹ hai bài gần hướng với `tri`

29/12/2026. Câu hỏi: hai bài này có trùng với [mạng ba nhánh](../05-mang-pho/thu-nghiem-mang-ba-nhanh-2026-12-29.md) không, và ta học được gì?

**Trả lời ngắn:** bài sơ sinh 2026 không trùng ý. Bài UCC chỉ đọc được tóm tắt nên chưa kết luận được về kiến trúc, nhưng nó chặn một cách nói: không được viết ta là bên đầu tiên xét một mô hình cho nhiều lứa tuổi.

| Bài | Đọc được |
|---|---|
| [Xu và Zheng 2026, DA-STNet, Sensors](https://pmc.ncbi.nlm.nih.gov/articles/PMC12899056/) | Toàn văn, xem hình 10 và 12. Bản web thiếu vài con số trong công thức (tốc độ học, batch, số epoch) |
| [Pampana và cộng sự 2023, UCC, ISSC](https://research.ucc.ie/en/publications/can-a-pre-trained-eeg-neonatal-model-be-used-for-seizure-detectio/) | **Chỉ tóm tắt.** Trang IEEE không tải được |
| [O'Shea và cộng sự 2020, Neural Networks](https://arxiv.org/pdf/2105.13854) | Toàn văn. Đọc thêm vì cùng nhóm Cork và là mạng sơ sinh của họ. Tóm tắt bài UCC **không** nói mạng gốc có phải bài này không |

## 1. DA-STNet (2026)

**Cách làm.** Cửa sổ 2 giây, 18 kênh, 128 Hz. Phổ STFT lấy log rồi chuẩn hóa z. ResNet-18 rút gọn dùng chung cho từng kênh, Bi-LSTM quét qua 18 kênh, attention gộp kênh. Một nhánh phụ đoán danh tính bé, đảo gradient để đặc trưng bớt phụ thuộc vào từng bé.

**So với `tri`**

| | DA-STNet | `tri` |
|---|---|---|
| Đầu vào | Ảnh phổ 2 giây | Năng lượng dải tần, thay đổi so với nền, độ lặp lại |
| So với nền của chính người bệnh | Không có | Có, 900 giây quá khứ |
| Đo độ lặp lại của sóng | Không có | Có |
| Xử lý khác biệt giữa người | Đảo gradient theo danh tính | So với nền |
| Trộn kênh | Bi-LSTM và attention | Không có khối riêng cho đồ thị kênh |
| Chấm | Cửa sổ; AUC, F1 | EEG liên tục; độ nhạy theo cơn ở mức báo giả/giờ |

Giống nhau: phổ log và mã hóa từng kênh bằng trọng số chung. Hai ý này đã phổ biến.

**Kết quả họ báo:** AUC 0,9998, F1 0,9952. Ablation (hình 12): khung cơ bản 0,9776; thêm attention 0,9889; thêm đảo gradient 0,9877; đủ cả hai 0,9998.

**Vì sao không so trực tiếp được**

- **Chọn bé dễ:** chỉ 30 trong 79 bé, là các bé có ít bất đồng giữa chuyên gia nhất. Bé test cũng nằm trong nhóm đã chọn này.
- **Có thể đã nhìn test:** bài chia 24 bé train, 6 bé validation, dừng sớm và giữ trọng số theo AUC của validation, rồi báo trung bình năm validation. Bài không mô tả bộ test riêng.
- **Thiếu dữ liệu liên tục:** 16.514 cửa sổ từ 30 bé, ít hơn nhiều so với khoảng một giờ mỗi bé ở bước 1 giây. Bài không nói rõ đã bỏ cửa sổ nào. Không có báo giả mỗi giờ.
- **Bảng so sánh** lấy số từ các bài khác, không chạy lại trên cùng 30 bé.
- **Số baseline không khớp ngay:** hình 10 ghi AUC trung bình 0,87 cho mạng cơ bản khi thiếu dữ liệu, có nhóm chỉ 0,72; hình 12 ghi 0,9776. Bài không nói rõ hai điều kiện khác nhau thế nào.
- Điểm đúng của bài: chia theo bé, và tự nêu giới hạn 30 bé.

### Kiểm tra bằng điểm của ta: 30 bé đó có dễ hơn không?

Có. Dùng điểm đã lưu của `tri`, 3 seed, không train lại. AUROC gộp, điểm làm mượt 10 giây. Mã: `scripts/spectral/selected_babies_report.py`; số: `results/spectral/selected_babies/helsinki.json`.

| Nhóm bé | AUROC |
|---|---:|
| Cả 79 bé | 78,8 |
| **30 bé họ chọn** | **91,2** |
| 49 bé còn lại | 77,4 |
| 15 bé có cơn và 15 bé không cơn, chọn ngẫu nhiên 100 lần | trung bình 79,2 (72,4 đến 86,0) |

Không lần chọn ngẫu nhiên nào đạt 91,2. Cùng một mạng, chỉ đổi nhóm bé, AUROC đã tăng 12,4 điểm. Phép này **không** chứng minh DA-STNet kém hay hơn `tri`, vì cửa sổ và cách train khác nhau.

## 2. Bài UCC (2023), chỉ từ tóm tắt

- Lấy một mạng phát hiện cơn sơ sinh có sẵn, chấm trên CHB-MIT, rồi tinh chỉnh trên trẻ em. Bản độc lập bệnh nhân đạt AUC trung bình 91,62%.
- Tác giả tự nhận là nghiên cứu đầu tiên xét một mô hình chung cho nhiều lứa tuổi.
- **Chưa biết:** mạng gốc, cách chia, AUC trước khi tinh chỉnh, báo giả mỗi giờ. Không được viết các điều này trong bài.
- **Khác câu hỏi của ta:** họ chuyển trọng số từ sơ sinh sang trẻ em. Ta giữ một kiến trúc và train lại từ đầu trên từng bộ. AUC của hai bên cũng tính trên dữ liệu và cửa sổ khác nhau.

## 3. O'Shea 2020, mạng sơ sinh của nhóm Cork

- Mạng tích chập thuần trên sóng thô: cửa sổ 8 giây, 32 Hz, lọc 0,5–12,8 Hz, lấy cực đại qua các kênh. Không có khối đo lặp lại hay so với nền **trong mạng**.
- Hậu xử lý: trung bình trượt 1 phút, chỉnh theo mức nền của xác suất, nới biên cơn. Đây là cùng ý với tầng chuẩn hóa của ta, và đã có trước.
- Train trên 18 bé, 834 giờ EEG của Cork; test một lần trên 79 bé Helsinki: **AUC gộp 95,6%**. SVM của Helsinki là 95,5% theo bài gốc của nó.
- Họ kết luận độ rộng vùng nhìn quan trọng hơn số lớp hay số tham số.
- Bài này cũng viết rằng cơn sơ sinh được nhận ra nhờ sự lặp lại và khác với nền. **Hai trực giác đứng sau `tri` vì vậy đã được nêu rõ trong tài liệu cũ.**

**Điều phải thừa nhận:** 95,6% cao hơn hẳn 78,8% của `tri` trên cùng 79 bé. Hai con số khác lượng dữ liệu train (834 giờ so với tối đa 128 giây mỗi lớp mỗi bé), khác hậu xử lý và khác đoạn chấm, nên không phải phép so kiến trúc. Nhưng người phản biện quen bài này sẽ hỏi, nên bài của ta phải nêu số đó và nói rõ ta dùng ít nhãn.

## 4. Suy ra cho bài của ta

1. **Tính mới của `tri` chưa bị hai bài này lấy mất**, với phần đã đọc được. Cách viết an toàn: một mạng nhỏ ghép thay đổi so với nền và độ lặp lại, và cho thấy mỗi bộ cần một loại thông tin khác nhau.
2. **Không viết** "đầu tiên so với nền", "đầu tiên dùng độ lặp lại", "đầu tiên cho nhiều lứa tuổi", hay "tốt nhất trên Helsinki".
3. **Trích DA-STNet** như một hướng khác để giảm khác biệt giữa người, kèm lưu ý họ chỉ dùng 30 bé chọn lọc.
4. **Còn thiếu:** toàn văn bài UCC. Cần tải bằng tài khoản thư viện của trường.
