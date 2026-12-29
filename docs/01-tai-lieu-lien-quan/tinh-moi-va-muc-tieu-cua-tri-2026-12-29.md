# `tri` có mới không, và có đúng bài toán không

29/12/2026, tối. Hai câu hỏi: (1) cách ghép của [`tri`](../05-mang-pho/kien-truc-tri.md) đã có ai làm chưa, (2) mỗi nhánh chỉ giúp một bộ dữ liệu thì có đúng mục tiêu phát hiện cơn không.

**Trả lời ngắn**

1. **Ghép "thay đổi so với nền" với "độ lặp lại" không mới.** Các thuật toán phát hiện cơn cổ điển đã dùng cả hai. Phần chưa thấy ai làm là dạng mạng nhỏ học được, ba nhánh có hàm mất mát riêng, và phép thử xem mỗi loại thông tin có ích ở đâu.
2. **Chưa chứng minh được `tri` là một mạng phát hiện cơn chung.** Hiện mỗi bộ được train riêng, và mỗi nhánh mới chỉ có ích rõ trên đúng một bộ.

## 1. Tổ tiên gần nhất là thuật toán cổ điển

| Công trình | So với nền | Độ lặp lại | Đọc được |
|---|---|---|---|
| Saab và Gotman 2005, EEG da đầu | Có, biên độ tương đối | Có, độ đều của biên độ | Kết quả tìm và trang tóm tắt |
| [Deburchgraeve 2008](https://pure.eur.nl/en/publications/automated-neonatal-seizure-detection-mimicking-a-human-observer-r), sơ sinh | Có, đoạn năng lượng cao và mức tăng dưới 8 Hz | Có, tương quan với các đoạn trước và tự tương quan | Kết quả tìm và bài tổng quan |
| NeoGuard 2011 và bản của Ansari, sơ sinh | Có | Có, hai bộ dò chạy song song | [Bài tổng quan 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6905345/) |
| EpiScan 2011, người lớn | Có tầng thích nghi theo người | Có, phân tích sóng tuần hoàn | Kết quả tìm |
| Tapani 2019, SVM trên Helsinki | Chưa rõ | Có, tương quan gai và tương quan thời gian–tần số | Kết quả tìm |

Hai bộ dò song song của Deburchgraeve rất gần ý "nhiều nhánh, mỗi nhánh một dấu hiệu". Khác biệt của `tri`: học từ dữ liệu thay vì đặt ngưỡng tay, thêm nhánh phổ, trung bình logit thay vì ghép luật, cùng một cấu trúc cho mọi bộ. **Phải trích nhóm này trong bài.**

## 2. Các mạng mới 2025–2026

| Bài | Nhánh | So với nền | Độ lặp lại | Loss riêng từng nhánh | Cách chấm |
|---|---|---|---|---|---|
| [WDB-CNN, Sensors 12/2026](https://www.mdpi.com/1424-8220/26/24/7886) | Sóng thô và phổ, 9.574 tham số | Không nêu | Không nêu | Không nêu | Chính: chia theo cửa sổ, 58 bé Helsinki; có thêm bỏ từng bé |
| [ConvNeXt-BiLSTM, 2026](https://arxiv.org/abs/2609.22141) | Sóng thô và ảnh wavelet, 28,26 triệu tham số | Không nêu | Không nêu | Không | 14 người CHB-MIT, theo cửa sổ |
| [EEG và ECG sơ sinh](https://arxiv.org/abs/2511.14110) | Một mạng | Không nêu | Không nêu | Không | Dự báo cơn, 9 bé |
| [Học liên kết bốn bộ](https://arxiv.org/abs/2508.08159) | Một mạng | Không nêu | Không nêu | Không | Dự báo cơn; không nói chia theo người hay cửa sổ |
| `tri` | Phổ, thay đổi, lặp lại, 29.547 tham số | Có | Có | Có | Người mới, EEG liên tục |

- **WDB-CNN là bài nhỏ gọn phải trích.** Nó nhỏ hơn `tri`, nên không viết "`tri` là mạng nhẹ nhất". AUC của nó giảm từ 91,4 (cùng bé) xuống 77,5 (bỏ từng bé), cùng hướng với kết luận của ta về cách chia.
- **Bài học liên kết** có train chung một bộ trọng số trên CHB-MIT, Helsinki, Siena và NCH. Mạng train trên Helsinki chỉ đúng 52,4% trên CHB-MIT. Đây là dự báo cơn, không phải phát hiện, nhưng cho thấy đổi lứa tuổi là khó. Không được viết "đầu tiên train chung nhiều lứa tuổi" mà không nói rõ là bài toán nào.

**Chưa đọc được toàn văn:** Saab và Gotman 2005, Deburchgraeve 2008, EpiScan, Tapani 2019, UCC 2023, và một bài [Scientific Reports 2026](https://www.nature.com/articles/s41598-026-55673-9) (máy chủ báo lỗi 503). Không trích chi tiết của các bài này trước khi đọc.

## 3. Mỗi nhánh giúp ai?

Dùng lại điểm đã lưu, công thức `ours`, 3 seed, không train lại. Chênh S khi có nhánh so với khi bỏ nhánh. "Tăng" và "giảm" là số người lệch quá 5 điểm.

| Nhánh | Bộ | Chênh S (95%) | Tăng | Giảm | Gần như không đổi |
|---|---|---|---:|---:|---:|
| Thay đổi so với nền | CHB-MIT, 23 người | **+7,0 (1,6 đến 12,5)** | 7 | 1 | 15 |
| | Helsinki, 46 bé | −1,0 (−4,6 đến 2,5) | 8 | 7 | 31 |
| Độ lặp lại | CHB-MIT | +1,2 (−1,1 đến 3,5) | 2 | 1 | 20 |
| | Helsinki | **+10,5 (4,1 đến 16,8)** | 20 | 4 | 22 |
| Phổ | CHB-MIT | −0,3 (−3,5 đến 2,8) | 2 | 3 | 18 |
| | Helsinki | −0,2 (−5,3 đến 5,0) | 13 | 5 | 28 |

- **Lo ngại là có cơ sở.** Mỗi nhánh mới chỉ có ích rõ trên một bộ, và ta chọn chúng sau khi đã nhìn hai bộ này.
- **Chưa được giải thích là do lứa tuổi.** Hai bộ còn khác thiết bị, loại bệnh và độ dài. Phần được chấm có trung vị 22,2 giờ mỗi ca ở CHB-MIT nhưng chỉ 1,1 giờ ở Helsinki, trong khi nền cần khoảng 900 giây để ổn định. Nhánh thay đổi có thể không giúp ở Helsinki chỉ vì bản ghi ngắn.
- **Siena chưa cứu được luận điểm.** Bản nhiều nhánh `tri` hơn mạng phổ +1,2 (−10,8 đến 13,2).
- **Dấu hiệu tốt:** khi train trên CHB-MIT rồi test thẳng trên Siena, thêm khối nền làm S tăng 12,9 (−1,6 đến 27,4) và AUROC tăng 15,2 (1,6 đến 28,8), xem [trang Siena](../05-mang-pho/thu-nghiem-siena-2026-12-28.md). Đúng lý do đặt khối này, nhưng chỉ có 14 người.
- **Nhánh thừa ít gây hại:** ở bộ mà nhánh không giúp, thêm nhánh không làm S giảm rõ. Đây là lý do giữ cả hai trong một mạng: khi gặp người mới, ta không biết trước dấu hiệu nào có ích.

## 4. Phép thử cần làm

Mục tiêu của bài toán là phát hiện cơn ở người chưa gặp. Bằng chứng trực tiếp là **một bộ trọng số dùng cho cả ba bộ**:

- Gộp người train của CHB-MIT, Helsinki và Siena, train một `tri` duy nhất, không cho mạng biết người đó thuộc bộ nào.
- Test trên người chưa thấy của từng bộ, chấm như hiện nay.
- So với: `tri` train riêng từng bộ; `tri` gộp nhưng bỏ từng nhánh; mạng phổ và EEGNet cũng train gộp.
- Đọc kết quả: nếu bản gộp giữ được S của bản riêng, và bỏ nhánh nào cũng làm giảm S trung bình ba bộ, thì được viết `tri` là một mạng chung. Nếu không, bài phải nói rõ mạng cần train lại cho từng nhóm bệnh nhân.

Quy tắc bằng số phải viết trước khi chạy. Phép thử này vẫn dùng ba bộ đã xem, nên không thay được một bộ hoàn toàn mới.

## 5. Cách viết trong bài

- **Dùng:** "một mạng nhỏ đưa hai dấu hiệu quen thuộc của cơn, thay đổi so với nền và sự lặp lại, vào cùng một mô hình học được, đánh giá trên người mới với EEG liên tục".
- **Không dùng:** "đầu tiên kết hợp nền và nhịp", "nhánh cho trẻ em và nhánh cho sơ sinh", "mạng nhẹ nhất", "mô hình chung cho mọi lứa tuổi".
