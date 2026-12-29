# Lý thuyết khối phổ

28/12/2026. Trang này giải thích **vì sao** từng bước của mạng phổ hoạt động. Thông số và kết quả nằm ở [kiến trúc mạng phổ](kien-truc-mang-pho.md). Mã: `src/spectral/bands.py`, `src/spectral/model.py`.

## 1. Bài toán

Mỗi giây, với EEG 18 kênh $x_c(t)$, mạng cần cho một điểm $s_t$: giây này có thuộc cơn không. Mạng phải chạy trên **người chưa từng thấy**, nên cần đặc trưng ít phụ thuộc vào người.

Cơn động kinh trên EEG thường hiện ra như:

- **nhịp đều lặp lại** ở một tần số (thường 3–30 Hz), tức năng lượng dồn vào một dải hẹp;
- **biên độ tăng** so với lúc thường;
- tần số **trôi dần** trong cơn (thường giảm dần);
- xuất hiện ở **một nhóm kênh**, không nhất thiết mọi kênh.

Ba điểm đầu đều là thay đổi về **năng lượng theo tần số**. Đó là lý do một khối chỉ đo phổ đã giữ được phần lớn thông tin.

## 2. Từ tín hiệu đến năng lượng dải tần

**Cửa sổ.** Mỗi giây lấy đoạn 2 giây gần nhất (256 mẫu ở 128 Hz), nhân với cửa sổ Hann $w(n)$ để hai đầu đoạn về 0. Nếu cắt thẳng, chỗ cắt tạo ra tần số giả (rò phổ).

**Biến đổi Fourier.** Phổ công suất của kênh $c$:

$$P_c(f) = \left| \sum_n w(n)\, x_c(n)\, e^{-i 2\pi f n / F_s} \right|^2$$

Độ phân giải tần số là $1/2$ giây $= 0{,}5$ Hz, đủ để tách các dải dưới.

**Gộp thành 10 dải.** Biên (Hz): 0,5 · 2 · 4 · 6 · 8 · 10 · 13 · 17 · 23 · 30 · 45.

$$E_{c,k} = \frac{1}{|B_k|} \sum_{f \in B_k} P_c(f)$$

Dải hẹp ở tần số thấp (delta, theta) vì phần lớn nhịp cơn nằm ở đó và hai nhịp gần nhau như 3 Hz và 5 Hz có ý nghĩa khác nhau. Dải rộng hơn ở tần số cao vì ở đó chỉ cần biết "có nhiều hoạt động nhanh không". Trên 45 Hz bị bỏ để tránh nhiễu điện lưới 50/60 Hz và nhiễu cơ.

**Hai cửa sổ.** Tính hai lần, cho hai cửa sổ lệch nhau 0,5 giây. Mạng thấy năng lượng đang tăng hay giảm, tức một chút thông tin thời gian. Tổng mỗi kênh: 10 dải × 2 cửa sổ = 20 số. Tất cả chỉ dùng quá khứ, khoảng 2,5 giây tín hiệu.

Bước này **không có tham số học**. Đây là phép đo cố định, giống bộ lọc dải trong các detector cổ điển (Gotman, Shoeb).

## 3. Vì sao lấy log

$$v_{c,k} = \log_{10}\!\left(\frac{E_{c,k}}{\sigma^2} + 0{,}01\right)$$

$\sigma$ là độ lệch chuẩn của tín hiệu trong tập train, để số không quá lớn. Lấy log có ba lợi ích.

1. **Biến hệ số nhân thành hằng số cộng.** Nếu người B có EEG mạnh gấp $g$ lần người A (do hộp sọ, điện cực, máy), mọi năng lượng nhân $g^2$. Sau log, mọi dải chỉ cộng thêm cùng một hằng $2\log_{10} g$. Hình dạng phổ giữ nguyên. Mạng tuyến tính phía sau dễ học "dải này cao hơn dải kia bao nhiêu" hơn là "dải này bằng bao nhiêu".
2. **Nén khoảng giá trị.** Năng lượng EEG trải nhiều bậc độ lớn: delta lớn hơn beta hàng trăm lần. Không có log, vài dải lớn sẽ lấn át phần còn lại.
3. **Gần phân phối chuẩn hơn.** Năng lượng có phân phối lệch phải; log làm nó cân hơn, hợp với BatchNorm và lớp tuyến tính.

Số $+0{,}01$ tránh $\log 0$ khi một kênh gần như phẳng (điện cực rời).

**Giới hạn:** log không xoá hết khác biệt giữa người. Hằng $2\log_{10} g$ vẫn còn, chỉ là đơn giản hơn. Khối nền bệnh nhân (mục 7) được nghĩ ra để trừ đúng hằng này.

## 4. Lớp dùng chung cho mọi kênh

$$h_c = \mathrm{GELU}\big(W \cdot \mathrm{BN}(v_c) + b\big), \quad W \in \mathbb{R}^{16 \times 20}$$

- **BatchNorm** đưa từng dải về trung bình 0, phương sai 1 trên tập train. Dải delta và dải gamma vì thế có cùng thang.
- **Cùng $W$ cho cả 18 kênh.** Mạng học một cách chung để đọc phổ, ví dụ "theta tăng mà delta không tăng thì đáng ngờ", rồi áp cho mọi kênh. Một kênh có cơn trông giống nhau dù nằm ở thái dương hay trán. Dùng chung cũng giảm tham số 18 lần (336 thay vì 6.048), quan trọng khi chỉ có khoảng 128 giây cơn mỗi ca nguồn.
- **16 chiều** là bản tóm tắt của 20 số: tổ hợp các dải mà mạng thấy có ích.

Đây là ý của paper gốc mà ta giữ: xử lý phổ **riêng từng kênh** trước khi trộn.

## 5. Trộn 18 kênh

$$z = \mathrm{GELU}\big(U \cdot \mathrm{Dropout}_{0,5}([h_1; h_2; \dots; h_{18}])\big), \quad U \in \mathbb{R}^{32 \times 288}$$

Nối thẳng 18 vector rồi qua một lớp tuyến tính. Lớp này **biết kênh nào là kênh nào** (vị trí trong vector), nên học được "cơn ở thái dương trái" khác "nhiễu ở mọi kênh cùng lúc". Nhiễu cử động thường đẩy năng lượng lên **mọi kênh**; cơn thường chỉ ở **một nhóm kênh**.

Đây là phần lớn nhất (9.248 tham số). Dropout 0,5 chống học thuộc vì dữ liệu ít.

Đồ thị cố định, đồ thị động và attention giữa kênh đều được thử thay bước này và không hơn ([trộn kênh](thu-nghiem-tron-kenh-2026-12-28.md)). Cách giải thích khả dĩ: với 18 kênh, lớp tuyến tính đã đủ sức học quan hệ không gian; đồ thị chỉ thêm ràng buộc mà dữ liệu ít không tận dụng được.

**Lật trái–phải khi train.** Đổi chỗ các kênh bán cầu trái với phải. Cơn bên trái và bên phải là cùng một hiện tượng, nên mạng thấy gấp đôi số dạng cơn mà không cần thêm nhãn.

## 6. Phân loại và hậu xử lý

$$s_t = u^\top \mathrm{Dropout}_{0,2}(z) + c$$

Một số thực mỗi giây (logit). Sau đó **W-EWMA** chuẩn hoá điểm theo lịch sử của chính người đang theo dõi: trừ trung bình trượt, chia độ lệch trượt (hằng số thời gian 900 giây, chỉ dùng quá khứ). Cuối cùng làm mượt, so với ngưỡng và gộp báo động như benchmark chính.

Như vậy có **hai lớp chống khác biệt giữa người**:

| Ở đâu | Cách | Xử lý gì |
|---|---|---|
| Đầu vào | Log năng lượng | Biến hệ số khuếch đại thành hằng cộng |
| Đầu ra | W-EWMA | Đưa điểm của mọi người về cùng thang trước khi so ngưỡng |

## 7. Khối nền bệnh nhân (tùy chọn, hiện không dùng)

$$r_{c,k}(t) = v_{c,k}(t) - \bar v_{c,k}(t-1), \quad \bar v(t) = (1-\alpha)\,\bar v(t-1) + \alpha\, v(t), \; \alpha = 1/900$$

Mạng nhận thêm $r$: log năng lượng hiện tại trừ nền 15 phút của chính người đó. Về lý thuyết, $r$ xoá đúng hằng $2\log_{10} g$ ở mục 3, nên mạng chỉ thấy **độ lệch so với bình thường của người này**.

Thực tế: giúp trên CHB-MIT (+5,5), hại trên Helsinki (−8,1), không rõ trên Siena (−2,2). Nguyên nhân chưa tìm ra; rò cơn vào nền đã bị loại trừ. Vì vậy khối này **không có trong cấu hình chính**.

## 8. Mạng này tương ứng với gì

| Phần | Tương đương cổ điển |
|---|---|
| Năng lượng dải tần theo kênh | Bộ lọc dải của Shoeb & Guttag (2010): 8 dải, 18 kênh, ghép 3 đoạn 2 giây |
| Log năng lượng | ShallowConvNet, FBCNet (bình phương → trung bình → log) |
| Lớp chung mỗi kênh + nối kênh | Một mạng nhỏ thay cho SVM |
| W-EWMA | Chuẩn hoá theo bệnh nhân (Bogaarts 2016, Logesparan 2015) |

Vì vậy nên gọi đây là **một baseline phổ đơn giản và mạnh**, không phải kiến trúc mới. Điều có giá trị là bằng chứng có đối chứng rằng các khối phức tạp hơn không thêm được gì đo được khi đánh giá trên người mới.

## 9. Giả định và giới hạn

- **Chỉ thấy khoảng 2,5 giây.** Không học được sự trôi tần số kéo dài nhiều giây; phần này để W-EWMA và làm mượt lo. Ngữ cảnh 10–31 giây trong mạng đã thử và không giúp.
- **Mất pha và hình dạng sóng.** Phổ công suất bỏ pha, nên gai nhọn và sóng sin cùng năng lượng trông như nhau. Nhánh sóng thô lẽ ra bù được, nhưng thực nghiệm cho thấy nó không thêm gì.
- **Dải cố định.** Chưa thử dải học được (SincNet, FBCNet).
- **Không xử lý nhiễu riêng.** Nhiễu cơ, nhai, cử động cũng tăng năng lượng; mạng phải tự học phân biệt từ vài nghìn giây nền.
