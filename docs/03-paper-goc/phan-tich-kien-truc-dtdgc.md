# Phân tích kiến trúc DTDGC-SSFFN và ảnh hưởng của cách chia dữ liệu

> Xem [kết quả CP và bản V1 + Channel Conv](../99-luu-tru/tien-do-cp-2026-12-20.md). Các phép thử rò rỉ dưới đây do nhóm chủ động tạo. Chúng không xác định cách tác giả gốc đã thực hiện thí nghiệm. Các mức FA/h là mục tiêu [hiệu chỉnh hậu nghiệm](../02-benchmark/hieu-chinh-nguong-fa.md).

<p class="tag">Nhóm NCKH dtdgc-ssffn · bản 3 sau hai vòng phản biện · 17/12/2026 · Bài được phân tích: Ma và cộng sự, <i>Complex &amp; Intelligent Systems</i> 2026, DOI 10.1007/s40747-026-02358-5</p>

## Thuật ngữ dùng trong tài liệu

| Thuật ngữ | Nghĩa |
|---|---|
| **Chia theo email** | Protocol tác giả mô tả qua email: train trên đợt cơn đầu, test 500 giây rút từ các file ghi sau. Không có cửa sổ test nào chồng lên cửa sổ train, nhưng train và test vẫn cùng một bệnh nhân. |
| **pool-train-augment** | Sinh 500 mẫu mỗi lớp từ các file train (cửa sổ 1 s, cửa sổ lệch 0,5 s, bản sao có nhiễu), **rồi mới** chia ngẫu nhiên 400 train / 100 test. |
| **pool-all-overlap** | Cắt cửa sổ chồng bước 0,5 s trên tất cả các file, lấy 500 cửa sổ đầu mỗi lớp, rồi chia ngẫu nhiên 400 / 100. Cửa sổ test có thể chỉ lệch 0,5 s so với một cửa sổ train. |
| **pool-all-augment** | Như pool-train-augment, nhưng sinh mẫu từ tất cả các file của bệnh nhân, kể cả các file chứa cơn sau. |
| **Cách chia rò rỉ** | Các kiểu `pool-*` ở trên: sinh hoặc cắt cửa sổ trước, chia train/test sau, nên cửa sổ test có thể nằm sát cửa sổ train trong cùng một đoạn ghi. |
| **Chia sạch** | Train và test tách theo thời gian hoặc theo cơn, không có cửa sổ test nào nằm trong cùng đoạn ghi gần cửa sổ train. Trong tài liệu này gồm chia theo email và benchmark sạch. |
| **Benchmark sạch** | Benchmark của nhóm: quét EEG liên tục, giữ các cơn sau để test, đo độ nhạy tại 1 và 2 báo động sai mỗi giờ (FA/h). Khác với "chia theo email". |
| **PS / CP / FT** | Train riêng từng bệnh nhân / train trên các bệnh nhân khác / tinh chỉnh từ CP bằng 60, 180 hoặc 300 giây của bệnh nhân đó. |
| **Đợt** | Các cơn cách nhau dưới 1 giờ, được gộp thành một. |

**Nhãn bằng chứng.** *[đo]* là số chạy được, hoặc đọc trực tiếp từ code, file kết quả hay bảng của paper. *[suy luận]* là kết luận rút từ số đo nhưng chưa kiểm chứng riêng. *[đoán]* là giả thuyết. *[paper]* là nội dung đọc trực tiếp trên trang Springer của bài (thân các bảng 3–9 và các mục Experiment setup, Results). **Cần kiểm chứng nguồn thực tế** đánh dấu nguồn chỉ đọc qua đoạn trích tìm kiếm.

## Kết luận chính

1. **Điểm cao dưới cách chia rò rỉ không đến từ kiến trúc, và một phần lớn đến từ việc cửa sổ test nằm sát cửa sổ train.** Trên chb01, một bộ phân loại láng giềng gần nhất (1-NN) **không có tham số học**, chỉ so năng lượng 5 dải tần của 18 kênh, đạt 89,6 % ở 5 lớp với pool-all-overlap, ngang DTDGC (88,6 %) *[đo; 1 ca, 1 lần rút]*. Khi chỉ cấm 1-NN dùng khoảng 3 cửa sổ train cách cửa sổ test không quá 1 giây trong cùng file, điểm tụt xuống 77,8 %. Bỏ cùng số cửa sổ cùng lớp một cách ngẫu nhiên thì điểm giữ nguyên 89,6 % *[đo, mục 5.1]*. Vậy cửa sổ hàng xóm về thời gian đóng góp khoảng 12 điểm ở 5 lớp. Phần còn lại của bước nhảy so với chia theo email (42,9 %) chưa được giải thích hết *[suy luận từ đo; 1 ca, 1 lần rút]*.
2. **Khoảng cách giữa DTDGC và baseline trong paper không đáng tin.** Paper tự mâu thuẫn: cùng bài toán 5 lớp, phần chữ ghi EEGNet 73,11 %, Bảng 9 ghi 88,22 %; DCN 78,22 % so với 89,68 %. Paper không mô tả cách train baseline *[paper]*. Qua cùng runner trên chb01, EEGNet chuẩn không thua DTDGC quá mức nhiễu ở 2 và 3 lớp dưới cả ba cách chia đã thử, với cả lr 1e-4 (EEGNet 3 seed) lẫn lr 0,01 của paper (1 seed). Ở 2 và 3 lớp, số DTDGC chỉ có 1 seed *[đo; 1 ca]*.
3. **DTDGC khớp được nhãn ngẫu nhiên, EEGNet thì không, nhưng điều đó không giúp DTDGC thắng.** DTDGC khớp 93,5 % nhãn xáo trộn ngẫu nhiên; EEGNet chỉ 35,2 % (lr 1e-4) và 45,7 % (lr 0,01) *[đo, mục 5.3]*. Ở 5 lớp pool-all-overlap, DTDGC (3 seed) đạt 83,4 ± 3,2 %, EEGNet lr 1e-4 (3 seed) 80,2 ± 1,7 %, EEGNet lr 0,01 (1 seed) 90,2 %. Chênh lệch giữa DTDGC và EEGNet lr 1e-4 nằm trong mức dao động giữa các seed. EEGNet lr 0,01 cao hơn trung bình DTDGC 6,8 điểm, nhưng chỉ có 1 seed *[đo; 1 ca]*.
4. **Trên benchmark sạch, DTDGC thua EEGNet ở kịch bản PS:** độ nhạy 41,8 % so với 57,9 % ở 1 FA/h (23 bệnh nhân, 3 seed, Wilcoxon p = 0,011). Ở CP và FT, độ nhạy không khác biệt có ý nghĩa, nhưng AUC theo cửa sổ của DTDGC ở CP thấp hơn trong cả 3 seed *[đo]*.
5. **Các khối nền tảng có cơ sở, nhưng cách nối chúng có điểm yếu.** Một phần điểm yếu nằm trong thiết kế của paper: đồ thị tĩnh, cửa sổ 1 giây, bước đọc ra gộp qua mọi kênh. Phần khác là lựa chọn của bản cài lại: lấy trung bình thay vì max, kích thước lớp `project`, chia sẻ trọng số q/k/v. Mục 3 tách rõ hai loại này *[code: đo; ảnh hưởng: suy luận, chưa có ablation]*.
6. **So với các bài cùng hướng, cách đánh giá của paper chưa đạt chuẩn hiện nay.** Paper chỉ báo accuracy theo cửa sổ trên tập test cân bằng 500 giây. Paper không đánh giá liên tục, không báo cáo báo động sai mỗi giờ, không báo cáo seed. Bảng so sánh với các công trình khác (Bảng 6) dùng số trích từ bài khác, với protocol khác *[paper]*.
7. **Hệ quả khi viết bài:** lấy EEGNet làm mốc mà mọi cải tiến phải vượt trên benchmark sạch, và báo cáo thêm phép thử "loại cửa sổ gần" (mục 5.1): điểm của một protocol phải gần như giữ nguyên khi cấm dùng các cửa sổ train nằm sát cửa sổ test về thời gian. 1-NN năng lượng dải tần đáng giữ làm mốc dưới, vì ngay cả khi chia theo email nó cũng ngang các model sâu trên chb01.

## 1. Bối cảnh

DTDGC-SSFFN phân loại từng cửa sổ EEG dài 1 giây trên CHB-MIT (18 kênh lưỡng cực, 256 Hz) và bộ sơ sinh Helsinki. Paper giải ba bài toán *[paper]*:

| Bài toán | Các lớp | Accuracy trung bình CHB-MIT (Bảng 1, 6) |
|---|---|---|
| 2 lớp | cơn / không cơn (gộp giữa các cơn và tiền cơn) | 99,44 % |
| 3 lớp | giữa các cơn / tiền cơn / cơn | 98,89 % |
| 5 lớp | giữa các cơn / tiền cơn I (60–40 phút) / II (40–20) / III (20–0) / cơn | 97,87 % |

Theo mục Experiment setup của paper: cửa sổ trượt 1 giây; chỉ cơn đầu tiên vào tập train, các cơn sau để test; mỗi lớp lấy ngẫu nhiên 400 giây, tổng 2.000 giây train; nếu thiếu dữ liệu cơn thì lấy lại với 50 % chồng lấn, "chỉ cho tập train"; Adam, lr 0,01, tối đa 200 epoch *[paper]*. Paper khẳng định dữ liệu test không xuất hiện trong tập train, nên tránh được rò rỉ.

Nhóm đã cài lại toàn bộ kiến trúc, vì tác giả không công bố code. Bản cài có 1.414.821 tham số. Bảng 9 của paper ghi 1.428 nghìn *[đo; paper]*.

[Kết quả tái lập](ket-qua-tai-lap-chb24.md) theo protocol tác giả mô tả qua email, 24 ca, lr 1e-4: **91,9 / 63,9 / 36,5 %** cho 2 / 3 / 5 lớp. Với lr 0,01 như paper, 72/72 lần chạy có lúc loss vượt 100, và kết quả đạt 83,8 / 55,0 / 28,6 % *[đo]*.

## 2. Sơ đồ tổng thể và dòng chảy kích thước

<svg width="720" height="330" viewBox="0 0 720 330" xmlns="http://www.w3.org/2000/svg" font-family="Segoe UI, sans-serif" font-size="10.5">
<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#555"/></marker></defs>
<rect x="5" y="135" width="78" height="44" rx="5" fill="#eaf0f6" stroke="#12355b"/><text x="44" y="153" text-anchor="middle">EEG 1 s</text><text x="44" y="168" text-anchor="middle">18 × 256</text>
<rect x="100" y="135" width="84" height="44" rx="5" fill="#e6f4ea" stroke="#2e7d32"/><text x="142" y="153" text-anchor="middle">Cổng kênh</text><text x="142" y="168" text-anchor="middle">684 tham số</text>
<line x1="83" y1="157" x2="98" y2="157" stroke="#555" marker-end="url(#a)"/>
<rect x="215" y="40" width="150" height="44" rx="5" fill="#e6f4ea" stroke="#2e7d32"/><text x="290" y="58" text-anchor="middle">Nhánh không gian MAGSCN</text><text x="290" y="73" text-anchor="middle">1.512 tham số → 56 × 64</text>
<rect x="205" y="200" width="70" height="44" rx="5" fill="#e6f4ea" stroke="#2e7d32"/><text x="240" y="218" text-anchor="middle">CWT 5 dải</text><text x="240" y="233" text-anchor="middle">5×18×256</text>
<rect x="285" y="200" width="80" height="44" rx="5" fill="#fff8e1" stroke="#b28704"/><text x="325" y="218" text-anchor="middle">Nhúng + đồ thị</text><text x="325" y="233" text-anchor="middle">185 nghìn</text>
<rect x="375" y="200" width="88" height="44" rx="5" fill="#fdecea" stroke="#c62828"/><text x="419" y="218" text-anchor="middle">Gộp qua 18 kênh</text><text x="419" y="233" text-anchor="middle">→ 320</text>
<rect x="473" y="200" width="100" height="44" rx="5" fill="#fdecea" stroke="#c62828"/><text x="523" y="218" text-anchor="middle">Linear 320→3584</text><text x="523" y="233" text-anchor="middle">1,15 triệu (81 %)</text>
<line x1="184" y1="150" x2="213" y2="70" stroke="#555" marker-end="url(#a)"/>
<line x1="184" y1="165" x2="203" y2="215" stroke="#555" marker-end="url(#a)"/>
<line x1="275" y1="222" x2="283" y2="222" stroke="#555" marker-end="url(#a)"/>
<line x1="365" y1="222" x2="373" y2="222" stroke="#555" marker-end="url(#a)"/>
<line x1="463" y1="222" x2="471" y2="222" stroke="#555" marker-end="url(#a)"/>
<rect x="455" y="110" width="110" height="50" rx="5" fill="#fdecea" stroke="#c62828"/><text x="510" y="128" text-anchor="middle">SSFFN</text><text x="510" y="142" text-anchor="middle">cross-attention</text><text x="510" y="155" text-anchor="middle">+ ModernTCN, 62 nghìn</text>
<line x1="365" y1="62" x2="470" y2="108" stroke="#555" marker-end="url(#a)"/>
<line x1="523" y1="200" x2="515" y2="162" stroke="#555" marker-end="url(#a)"/>
<rect x="590" y="110" width="120" height="50" rx="5" fill="#fdecea" stroke="#c62828"/><text x="650" y="128" text-anchor="middle">Flatten 7.168</text><text x="650" y="142" text-anchor="middle">→ Linear → lớp</text><text x="650" y="155" text-anchor="middle">14 nghìn</text>
<line x1="565" y1="135" x2="588" y2="135" stroke="#555" marker-end="url(#a)"/>
<rect x="10" y="280" width="14" height="10" fill="#e6f4ea" stroke="#2e7d32"/><text x="30" y="289">có cơ sở</text>
<rect x="95" y="280" width="14" height="10" fill="#fff8e1" stroke="#b28704"/><text x="115" y="289">có cơ sở một phần</text>
<rect x="225" y="280" width="14" height="10" fill="#fdecea" stroke="#c62828"/><text x="245" y="289">có vấn đề (xem mục 3)</text>
<text x="10" y="315" fill="#444">Kích thước tensor đo bằng hook trên bản cài của nhóm (width 64, features 56). Tổng 1.414.821 tham số; EEGNet-8,2: 1.650.</text>
</svg>

Dòng chảy kích thước của một cửa sổ, theo bản cài *[đo bằng hook PyTorch]*:

| Bước | Kích thước | Code | Paper quy định hay nhóm chọn |
|---|---|---|---|
| Đầu vào | 18 kênh × 256 mẫu | — | paper |
| Cổng kênh: phương sai → 18 trọng số | 18 → 18 | `models.py:204-205, 221` | paper (Eq. 1–3) |
| Nhánh không gian | 18 × 256 → 56 × 64 | `models.py:9-25` | cấu trúc: paper; kernel 5, 56 × 64: nhóm |
| CWT, 5 dải | 18 × 256 → 5 × 18 × 256 | `spectral_graph.py:40-65` | dải: paper; lưới 150 thang tuyến tính: nhóm |
| Nhúng mỗi dải | 18 × 256 → 18 × 64 | `spectral_graph.py:87-90` | cấu trúc: paper (Eq. 6); kích thước: nhóm |
| Đồ thị mỗi dải | 18 × 64 → 18 × 64 | `spectral_graph.py:68-78` | paper (Eq. 7–11) |
| Gộp qua 18 kênh, nối 5 dải | 5 × 18 × 64 → 320 | `spectral_graph.py:102` | paper dùng max (Eq. 12); nhóm dùng trung bình |
| `project` | 320 → 3.584 = 56 × 64 | `spectral_graph.py:92, 103` | paper có FC (Eq. 12); kích thước: nhóm |
| SSFFN + ModernTCN | 2 × (56 × 64) → 112 × 64 | `models.py:152-183, 33-51` | cấu trúc: paper; q/k/v dùng chung, cấu hình ModernTCN: nhóm |
| Phân loại | 7.168 → số lớp | `models.py:216, 239` | FC + softmax: paper; flatten: nhóm |

Số tham số theo khối *[đo]*:

| Khối | Tham số | Tỉ lệ |
|---|---|---|
| Cổng kênh | 684 | 0,05 % |
| Nhánh không gian MAGSCN | 1.512 | 0,1 % |
| CWT (chỉ lớp nén trong dải) | 63 | 0 % |
| Nhúng nút theo dải | 103.040 | 7,3 % |
| Đồ thị hai topology | 82.240 | 5,8 % |
| `project` | 1.150.464 | **81,3 %** |
| SSFFN + ModernTCN | 62.480 | 4,4 % |
| Bộ phân loại | 14.338 | 1,0 % |
| **Tổng** | **1.414.821** | |

Bảng 9 của paper ghi tổng 1.428 nghìn tham số. Vì tổng gần khớp, có thể bản gốc cũng dồn phần lớn tham số vào một lớp FC lớn ở nhánh phổ. Nhưng paper không cho phân bổ theo khối, nên điều này chưa kiểm chứng được *[đoán]*.

## 3. Từng khối

Mỗi khối gồm bốn phần: paper nói gì, nhóm cài thế nào, ý tưởng đúng ở đâu, và vấn đề. Phần vấn đề ghi rõ đó là vấn đề của **thiết kế paper** hay của **bản cài của nhóm**.

### 3.1 Tiền xử lý và cửa sổ 1 giây

**Paper:** lọc 0,5–50 Hz, 18 kênh lưỡng cực, chuẩn hóa z-score, cửa sổ trượt 1 giây *[paper]*.

**Bản cài:** `src/montage.py:3-7`. Danh sách kênh trong paper ghi `Fp2-P8`. File EDF không có kênh này, nên nhóm dùng `FP2-F8`, và tác giả đã xác nhận qua email. Bậc bộ lọc và việc fit z-score trên tập train là lựa chọn của nhóm.

**Ý tưởng:** cửa sổ ngắn cho độ trễ phát hiện thấp, hợp với phát hiện cơn theo thời gian thực.

**Vấn đề (thiết kế paper):**
- **Cửa sổ 1 giây có thể quá ngắn cho bài toán tiền cơn.** Một giây EEG khó chứa thông tin để phân biệt "40 phút trước cơn" với "20 phút trước cơn" *[suy luận]*. Theo [protocol email](ket-qua-tai-lap-chb24.md) (24 ca, lr 1e-4, lần rút test đầu), độ nhạy các lớp tiền cơn I/II/III chỉ 25 / 22 / 26 %, lớp giữa các cơn 36 %. Với 5 lớp cân bằng, đoán ngẫu nhiên cho 20 %.
- Cửa sổ ngắn còn làm mỗi cửa sổ rất giống cửa sổ liền kề. Đây là điều kiện để rò rỉ phát huy tác dụng (mục 5.1).

### 3.2 Cổng kênh theo phương sai (Eq. 1–3)

**Paper:** tính phương sai V_c của từng kênh, rồi `W = Sigmoid(W2 · GELU(W1 · V))` với W1, W2 cỡ 18 × 18, rồi nhân trọng số vào tín hiệu: `X' = X ⊗ W` *[paper]*.

**Bản cài:** `src/original/model.py` (lớp `DTDGC`, `channel_gate`). Khớp với paper. 684 tham số.

**Trực giác:** đây là cơ chế squeeze-and-excitation theo kênh. Kênh nào dao động mạnh thì được nhân trọng số khác. Khi có cơn, biên độ ở các kênh gần vùng khởi phát thường tăng.

**Vấn đề (thiết kế paper):** phương sai còn phản ánh trở kháng điện cực, nhiễu cơ và cách gắn điện cực của từng buổi ghi. Đặc trưng này có thể thành "dấu vân tay" của bản ghi khi train và test gần nhau *[đoán]*. Phần hạn chế của chính paper cũng nói cổng chỉ dùng phương sai có thể bỏ sót đặc trưng *[paper]*.

### 3.3 Nhánh không gian MAGSCN (Eq. 4)

**Paper:** `F_spa = Shuffle(Concat(SC(X'), DSC(SC(X'))))`. SC là tích chập 1 × 1 trộn 18 kênh, DSC là tích chập tách kênh, Shuffle xen kẽ hai nửa. Đây là kiểu GSConv. Kích thước kernel không được ghi *[paper]*.

**Bản cài:** `src/original/model.py` (lớp `MAGSCN`). Conv 1 × 1 đưa 18 kênh về 28 bản đồ; depthwise kernel 5 rồi pointwise; GELU; xen kẽ; average-pool về 64 bước. Kernel 5 là lựa chọn của nhóm. 1.512 tham số.

**Trực giác:** conv 1 × 1 qua kênh là một bộ lọc không gian học được, tức một tổ hợp tuyến tính của 18 kênh. Ý tưởng này gần với EEGNet và CSP.

**Vấn đề:**
- **(bản cài)** Kernel 5 ở 256 Hz chỉ bao 20 ms, nên nhánh này khó học bộ lọc tần số. EEGNet dùng kernel thời gian 64 mẫu (250 ms), đóng vai bộ lọc dải *[đo kích thước; ảnh hưởng: suy luận]*.
- **(cách đọc ablation của paper)** Bảng 3: chỉ dùng MAGSCN đạt 98,67 / 98,09 / 96,60 %, model đầy đủ đạt 99,68 / 99,22 / 97,87 % *[paper]*. Có thể đọc là nhánh nhỏ này đã đủ mạnh. Nhưng mục 4.2 cho thấy dưới protocol của paper, mọi biến thể đều trên 95 %. Vì vậy ablation này không đủ để kết luận khối nào thật sự có ích *[suy luận]*.

### 3.4 CWT và 5 dải tần (Eq. 5)

**Paper:** wavelet Morlet phức (băng thông 3, tần số tâm 3), 5 dải delta 0,5–4, theta 4–8, alpha 8–12, beta 12–30, gamma 30–50 Hz. Lưới thang đo không được ghi. Qua email, tác giả nói dùng 150 thang, mỗi dải có một lớp FC nén các thang *[paper, email]*.

**Bản cài:** `src/original/spectral_graph.py` (lớp `ScaleBank`). 150 thang trên lưới tuyến tính f = k · 256 / 300 Hz, lấy biên độ, nén mỗi dải bằng `Linear(n, 1)`. Số thang theo dải là delta 4, theta 5, alpha 5, beta 21, gamma 23 *[đo]*. Lưới này là phỏng đoán của nhóm.

**Trực giác:** CWT cho biết mỗi thời điểm có bao nhiêu năng lượng ở mỗi tần số. Cơn động kinh thường có dao động nhịp nhàng ở delta và theta.

**Vấn đề:**
- **(thiết kế paper)** Với cửa sổ 1 giây, dải delta khó đo. Một chu kỳ 0,5 Hz dài 2 giây, dài hơn cả cửa sổ, nên hiệu ứng biên của wavelet ở tần số thấp chiếm phần lớn cửa sổ *[suy luận]*.
- **(bản cài)** Lưới tuyến tính dồn 44 trên 58 thang vào beta và gamma *[đo]*. Nếu bản gốc dùng lưới khác, kết quả có thể khác.

### 3.5 Nhúng nút theo dải (Eq. 6)

**Paper:** `F = GELU(W2 · GELU(W1 · CWT(X')))` *[paper]*.

**Bản cài:** `src/original/spectral_graph.py` (lớp `DTDGCN`). Với mỗi dải, một MLP hai lớp ánh xạ 256 giá trị biên độ theo thời gian của mỗi kênh thành vector 64 chiều. Tổng 103.040 tham số.

**Trực giác:** mỗi kênh thành một "nút", mô tả bằng một vector 64 chiều tóm tắt diễn biến năng lượng trong dải đó.

**Vấn đề (cả hai):** `Linear(256, 64)` gán trọng số riêng cho từng vị trí thời gian. Cùng một mẫu sóng ở đầu hay ở cuối cửa sổ sẽ cho embedding khác nhau, nên model phải học lại mẫu đó ở mọi vị trí *[suy luận]*.

### 3.6 Đồ thị hai topology (Eq. 7–11)

**Paper:** hai ma trận kề nhị phân cố định theo montage. A_H nối các kênh cùng hàng ngang, A_V nối các kênh theo chuỗi dọc. Chuẩn hóa `A* = I + D^-1/2 A D^-1/2`, rồi `G = GELU(A* F W)`, rồi gộp hai nhánh. Paper thử tối đa 2 lớp GCN *[paper]*.

**Bản cài:** `src/montage.py:9-42`, `src/original/spectral_graph.py` (lớp `DualTopologyGraph`). Mỗi dải một lớp, gộp bằng `Linear(2w, w)` cộng residual. A_H và A_V có lần lượt 28 và 26 phần tử khác 0. Sau khi cộng ma trận đơn vị, A* có 46 và 44 phần tử khác 0. Cả hai là hằng số *[đo]*.

**Trực giác:** mỗi nút nhận thêm thông tin từ các kênh lân cận trên da đầu. Cơn lan theo vùng, nên làm mượt theo hàng xóm có thể giảm nhiễu.

**Vấn đề (thiết kế paper):**
- **Đồ thị là tĩnh.** Paper không định nghĩa ma trận kề nào học được hoặc phụ thuộc dữ liệu. Chữ "dynamic" trong tên có lẽ chỉ sự khác nhau giữa các dải tần *[paper; cách hiểu: suy luận]*.
- **Hàng xóm của kênh lưỡng cực khó diễn giải.** Mỗi kênh là hiệu của hai điện cực, nên "kênh bên cạnh" không ứng rõ với một vị trí trên da đầu *[suy luận]*.
- Bước gộp ngay sau đó (mục 3.7) bỏ đi phần lớn thông tin theo nút.
- Các bài graph gần đây dùng đồ thị phụ thuộc dữ liệu: đồ thị tương quan động (DCRNN), hoặc ma trận kề học được (CG-MambaNet, preprint). Đồ thị cố định theo montage có ít khả năng thích nghi hơn *[suy luận từ mục 6]*.

### 3.7 Đọc ra theo dải và lớp `project` (Eq. 12)

**Paper:** `F_spe = FC(GMP(concat các dải))`, trong đó GMP là global max pooling *[paper; công thức trong bản nguồn bị lỗi định dạng]*.

**Bản cài:** `src/original/spectral_graph.py` (lớp `DTDGCN`). Lấy **trung bình** qua 18 kênh (paper dùng max), được 5 × 64 = 320 số, rồi `Linear(320, 3584)` biến thành ma trận 56 × 64.

**Vấn đề:**
1. **(thiết kế paper, nặng thêm ở bản cài)** Mọi phép pooling toàn cục qua nút, max hay trung bình, đều bỏ thông tin "kênh nào đang có cơn". Đây chính là thông tin mà đồ thị được thiết kế để khai thác. Max giữ được tín hiệu mạnh nhất, nên có lẽ ít thiệt hơn trung bình khi cơn chỉ ở vài kênh *[suy luận]*.
2. **(bản cài)** Lớp `project` có 1.150.464 tham số, tức 81 % model *[đo]*. Đầu ra 3.584 chiều của nó chỉ là biến đổi tuyến tính của 320 số, nên luôn nằm trong một không gian con tối đa 320 chiều *[đo, đại số tuyến tính]*. Lớp này không thêm thông tin mới. Liệu nó có làm model dễ quá khớp hay không thì chưa đo được riêng *[đoán]*.
3. **(bản cài)** Ma trận 56 × 64 này không có trục thời gian, nhưng bước fusion sau đó lại xử lý trục 64 như trục thời gian (mục 3.8).

### 3.8 SSFFN: cross-attention hai chiều (Eq. 13–18)

**Paper:** Q, K, V với ma trận trọng số T × T. Hai bản đồ attention chéo, không gian → phổ và phổ → không gian, chia cho căn bậc hai số chiều, rồi cộng lại: `W_ss = softmax(Q1 K2ᵀ) + softmax(Q2 K1ᵀ)`. Đầu ra là `concat(W_ss V1 + F_spa, W_ss V2 + F_spe)` *[paper]*.

**Bản cài:** `src/original/model.py` (lớp `SSFFN`). q, k, v là `Linear(64, 64)` áp lên trục cuối (trục 64). Tích `Q Kᵀ` cho ma trận 56 × 56, tức attention giữa 56 hàng đặc trưng của hai nhánh. Hai luồng dùng chung một bộ q/k/v, vì paper không nói có tách hay không.

**Trực giác:** mỗi hàng đặc trưng của nhánh không gian "hỏi" các hàng của nhánh phổ xem hàng nào liên quan, rồi trộn thông tin theo mức liên quan, và ngược lại.

**Vấn đề:**
- **(bản cài)** Ở nhánh không gian, trục 64 là thời gian thật. Ở nhánh phổ, trục 64 là các chiều do `project` tạo ra. Dùng chung một `Linear(64, 64)` cho cả hai ngầm coi chúng là cùng một loại trục *[đo code; ảnh hưởng: suy luận]*.
- **(thiết kế paper)** Cộng hai ma trận softmax nên mỗi hàng có tổng bằng 2, khác attention chuẩn. Đây không phải lỗi, nhưng làm thang giá trị đầu ra gấp đôi.
- Theo Bảng 3, thêm SSFFN (không ModernTCN) vào hai nhánh tăng 0,60 / 0,24 / 0,81 điểm, dưới protocol của paper *[paper]*.

### 3.9 Khối thời gian ModernTCN (Eq. 19–20)

**Paper:** khối kiểu ModernTCN gồm tích chập tách kênh, BatchNorm và hai lớp FFN có residual. Kích thước kernel và số khối không được ghi; tác giả trả lời "xem repo ModernTCN" *[paper, email]*. Bảng 5: thay ModernTCN bằng LSTM được 97,48 %, bằng Bi-GRU được 97,21 %, ModernTCN được 97,87 % *[paper]*.

**Bản cài:** `src/original/model.py` (lớp `ModernTCNBlock`). Một khối, kernel lớn 51 cộng kernel nhỏ 5, tỉ lệ FFN 2. 33.488 tham số. Cấu hình chưa được tác giả xác nhận.

**Vấn đề (bản cài):** khối chạy trên 64 vị trí, trong đó một nửa đặc trưng (nhánh phổ) không mang thứ tự thời gian. Kernel 51 trên 64 vị trí gần như là một phép trộn toàn cục *[suy luận]*.

### 3.10 Bộ phân loại, hàm mất mát, huấn luyện

**Paper:** FC cộng softmax. Hàm mất mát và batch không ghi. Adam, lr 0,01, tối đa 200 epoch *[paper]*.

**Bản cài:** `src/original/model.py` (lớp `DTDGC`, `classifier`) flatten 7.168 chiều rồi qua một lớp Linear. Cross-entropy (`src/original/reproduction/paper_run.py:103`), batch 32 (giá trị mặc định của runner).

**Vấn đề:**
- **(bản cài)** Không có global pooling, nên trọng số phân loại gắn với từng ô của bản đồ 56 × 64 *[đo code]*.
- **(cả hai)** Không có tập validation, không dừng sớm. Với lr 1e-4 trên chb01, loss train cuối cùng chỉ còn 1e-6 đến 8e-3 ở cả 3 bài toán, tức model khớp gần như hoàn toàn 2.000 mẫu train *[đo, results/original/reproduction/d_author_protocol_24cases/lr1e-4/chb01_*class.json]*.
- Trong benchmark liên tục, xác suất lưu ở dạng float32 của DTDGC bằng đúng 1,0 ở 3 % số giây nền của PS CHB. Xem [đánh giá bão hòa xác suất](../02-benchmark/hieu-chinh-nguong-fa.md).

## 4. Protocol, ablation và baseline của paper

### 4.1 Cách chia dữ liệu

Paper viết rằng dữ liệu test không xuất hiện trong tập train, và cửa sổ chồng 50 % chỉ dùng để bổ sung tập train *[paper]*. Paper không nói cách rút cửa sổ test. Qua [email](phan-hoi-tac-gia.md), tác giả cho biết thêm: các cơn cách nhau dưới 1 giờ gộp thành một đợt, và tập test 500 giây (trong đó 400 giây không cơn) lấy từ `chb01_15`, `chb01_21`, `chb01_26`. Con số 100 cửa sổ mỗi loại ở bài toán 3 và 5 lớp là [giả định của nhóm](ket-qua-tai-lap-chb24.md). Bước lệch 0,5 giây là lựa chọn của nhóm cho cụm "cửa sổ chồng" trong email.

Với các giả định này, nhóm đạt 91,9 / 63,9 / 36,5 % trên 24 ca. Trong [thử nghiệm riêng trên chb01–08](../../results/original/leakage_probes/chb01_08/summary.md), sinh cửa sổ chồng trước rồi chia ngẫu nhiên cho khoảng 98–99 % ở 2 lớp và 75,6 % ở 5 lớp với DTDGC. Thử nghiệm cho thấy độ nhạy của kết quả với cách chia, chưa giải thích được nguồn gốc chênh lệch với bài báo.

### 4.2 Ablation của paper (Bảng 3, CHB-MIT, accuracy %)

| Cấu hình | 2 lớp | 3 lớp | 5 lớp |
|---|---|---|---|
| Chỉ MAGSCN | 98,67 | 98,09 | 96,60 |
| Chỉ DTDGCN | 98,11 | 97,38 | 95,94 |
| MAGSCN + DTDGCN | 98,89 | 98,63 | 96,68 |
| + SSFFN, không ModernTCN | 99,49 | 98,87 | 97,49 |
| + SSFFN, có ModernTCN (đầy đủ) | 99,68 | 99,22 | 97,87 |

*[paper]*. Ba điểm cần lưu ý:
- Mọi biến thể đều trên 95 %. Cách đánh giá quá dễ để phân biệt các thiết kế.
- Accuracy 2 lớp của model đầy đủ ở đây là 99,68, khác con số 99,44 ở Bảng 6, và paper không giải thích.
- Theo bản cài của nhóm, "chỉ MAGSCN" chỉ có vài nghìn tham số. Paper không cho số tham số của các biến thể *[suy luận]*.

### 4.3 Baseline của paper

Paper so với DCN, EEGNet (Lawhern và cộng sự) và TCN, chỉ mô tả kiến trúc chung. Paper không nêu siêu tham số, không nói baseline có train trên cùng cách chia hay không *[paper]*. Số liệu baseline xuất hiện ở hai chỗ và **không khớp nhau**:

| Baseline | Phần chữ (Hình 7), 5 lớp | Bảng 9, cùng dòng "Ours 97,87" | Tham số (Bảng 9) |
|---|---|---|---|
| DCN | 78,22 % | 89,68 % | 217,28 nghìn |
| EEGNet | 73,11 % | 88,22 % | 90,2 nghìn |
| TCN | 95,70 % | 94,86 % | 152 nghìn |
| DTDGC-SSFFN | 97,87 % | 97,87 % | 1.428 nghìn |

Ở 2 và 3 lớp, phần chữ chỉ ghi mức cải thiện: so với DCN / EEGNet / TCN là +18,92 / +11,74 / +4,84 (2 lớp) và +19,02 / +25,48 / +6,7 (3 lớp) *[paper]*. Nếu đây là chênh tuyệt đối, EEGNet của paper chỉ đạt khoảng 87,7 % ở 2 lớp *[suy luận]*.

Hai lưu ý thêm:
- **EEGNet của paper có 90,2 nghìn tham số,** gấp khoảng 55 lần EEGNet-8,2 chuẩn mà nhóm dùng (1.650). Cấu hình EEGNet của paper vì vậy khác cấu hình chuẩn, nhưng paper không nói khác thế nào *[paper; đo]*.
- **Bảng 6 so với các công trình khác bằng số trích từ bài của họ,** với protocol khác nhau. Đây không phải so sánh trên cùng điều kiện *[paper]*.

## 5. Vì sao điểm cao khi rò rỉ, thua khi chia sạch

### 5.1 Cơ chế rò rỉ

Code của nhóm tái tạo các kiểu rò rỉ ở `src/original/reproduction/author_protocol.py:166-196` và `src/original/reproduction/paper_protocol.py:187-228`. Trong pool-all-overlap, một cửa sổ test có thể chỉ lệch 0,5 giây so với một cửa sổ train, tức dùng chung 50 % mẫu tín hiệu. Trong pool-train-augment, cửa sổ test có thể là bản sao có nhiễu của chính một cửa sổ train. Khi đó model không cần hiểu cơn. Nó chỉ cần nhận ra đoạn tín hiệu đã gặp *[đo code]*.

Bài toán 5 lớp nhạy nhất với rò rỉ, vì các lớp tiền cơn I/II/III khác nhau chủ yếu ở **thời điểm ghi**. Nhận ra đoạn ghi là đủ để đoán đúng pha *[suy luận]*.

**Thí nghiệm kiểm tra: láng giềng gần nhất (1-NN).** Nếu điểm cao dưới rò rỉ chỉ đến từ việc nhận ra đoạn ghi, thì một bộ phân loại không học gì cũng phải đạt điểm cao. Nhóm chạy 1-NN qua đúng các cách chia và đúng các cửa sổ mà runner dùng (chb01, seed 7). Mỗi cửa sổ test được gán nhãn của cửa sổ train gần nó nhất, theo khoảng cách Euclid, với hai kiểu đặc trưng *[đo, CPU]*:
- **Tín hiệu thô:** 18 × 256 = 4.608 giá trị sau z-score.
- **Năng lượng dải tần:** log năng lượng phổ của 5 dải (0,5–4, 4–8, 8–12, 12–30, 30–50 Hz) trên 18 kênh, tức 90 số, chuẩn hóa theo tập train. Không có tham số nào được học.

Accuracy (%) 2 / 3 / 5 lớp. Chia theo email là trung bình 20 lần rút; các cách chia còn lại là 1 lần rút:

| Cách chia | 1-NN tín hiệu thô | 1-NN năng lượng dải tần | DTDGC (seed 7) | EEGNet lr 1e-4 (3 seed) |
|---|---|---|---|---|
| Chia theo email | 80,3 / 42,1 / 22,0 | **96,8 / 67,1 / 42,9** | 95,5 / 56,0 / 38,3 | 96,3 / 63,3 / 35,8 |
| pool-train-augment | 99,4 / 64,0 / 42,8 | 99,6 / 86,2 / 71,2 | 99,6 / 87,0 / 71,8 | 99,7 / 89,6 / 71,9 |
| pool-all-augment | 81,6 / 44,8 / 27,4 | 99,4 / 84,4 / 67,0 | 97,4 / 79,2 / 59,6 | chưa chạy |
| pool-all-overlap | 81,8 / 64,8 / 32,8 | **99,4 / 99,4 / 89,6** | 96,8 / 97,2 / 88,6 | 98,8 / 99,0 / 80,2 |

**Đọc kết quả:**
- **1-NN năng lượng dải tần, không học gì, ngang hai model sâu ở hầu hết các ô.** Ngoại lệ là 3 lớp với pool-train-augment, nơi 1-NN thấp hơn EEGNet 3,4 điểm. Ở 5 lớp với pool-all-overlap, 1-NN đạt 89,6 %, DTDGC 88,6 %. Riêng phép so này chưa chứng minh được rò rỉ, vì khi chia theo email (không chồng lấn) 1-NN cũng ngang các model sâu. Bằng chứng về rò rỉ là **bước nhảy** từ chia theo email lên pool-all-overlap (5 lớp: 42,9 → 89,6 %) và phép thử loại cửa sổ gần dưới đây.
- **1-NN tín hiệu thô thì thấp,** vì cửa sổ lệch 0,5 giây không trùng mẫu theo vị trí, nên khoảng cách Euclid trên tín hiệu thô không nhỏ. Rò rỉ ở đây không phải là bản sao gần giống hệt mà là sự giống nhau về phổ giữa các cửa sổ gần nhau trong cùng đoạn ghi *[suy luận; phép thử dưới đây kiểm tra trực tiếp]*. Riêng pool-train-augment, 1-NN tín hiệu thô đạt 97 % độ nhạy lớp cơn ở bài toán 5 lớp, vì cửa sổ cơn trong test có thể là bản sao có nhiễu của cửa sổ train *[suy luận]*.
- **Kể cả khi chia theo email,** 1-NN năng lượng dải tần (42,9 %) vẫn cao hơn DTDGC (38,3 %) và EEGNet (35,8 %) ở 5 lớp. Trên ca này, model sâu chưa vượt được một phương pháp thống kê đơn giản ở bài toán 5 lớp *[đo, 1 ca]*. Lý do có thể là cửa sổ 1 giây chứa quá ít thông tin tiền cơn (mục 3.1) *[suy luận]*.

**Phép thử loại cửa sổ gần.** Câu hỏi: điểm cao dưới `pool-all-*` có đến từ việc cửa sổ test nằm sát cửa sổ train về thời gian không? Với mỗi cửa sổ test, nhóm cấm 1-NN năng lượng dải tần dùng mọi cửa sổ train **trong cùng file** cách nó không quá Δ giây. Để tách ảnh hưởng của "bớt dữ liệu train", nhóm chạy thêm một đối chứng: bỏ **cùng số** cửa sổ train, chọn ngẫu nhiên **trong cùng lớp** với cửa sổ test (trung bình 5 lần). Đối chứng phải cùng lớp, vì các cửa sổ bị cấm theo thời gian hầu hết thuộc lớp của chính cửa sổ test. Ca chb01, seed 7, 1 lần rút test *[đo, CPU; `results/original/leakage_probes/chb01/runs/knn_gap.json`, `knn_gap_classmatched.json`]*.

Accuracy 5 lớp (%):

| Δ (giây) | Số cửa sổ train bị cấm, trung bình mỗi cửa sổ test | pool-all-overlap | Đối chứng bỏ ngẫu nhiên cùng lớp | pool-all-augment | Đối chứng bỏ ngẫu nhiên cùng lớp |
|---|---|---|---|---|---|
| không cấm | 0 | 89,6 | 89,6 | 67,0 | 67,0 |
| 1 | 3 (overlap) / 1 (augment) | 77,8 | 89,6 | 66,2 | 67,0 |
| 5 | 16 / 3 | 77,2 | 89,1 | 65,4 | 67,0 |
| 30 | 87 / 16 | 72,8 | 86,4 | 63,0 | 66,8 |
| 60 | 157 / 26 | 68,2 | 81,1 | 62,6 | 66,7 |
| 300 | 363 / 66 | 19,0 | 16,8 | 50,2 | 64,2 |

Ở 3 lớp với pool-all-overlap, accuracy giảm từ 99,4 % (không cấm) xuống 97,0 % (Δ = 60) và 77,8 % (Δ = 300). Ở 2 lớp, accuracy chỉ giảm từ 99,4 % xuống 96,6 % *[đo]*.

**Đọc kết quả:**
- **Cửa sổ hàng xóm về thời gian đóng góp một phần lớn điểm 5 lớp.** Chỉ cấm khoảng 3 cửa sổ sát nhất (±1 s) đã làm mất 11,8 điểm, trong khi bỏ cùng số cửa sổ cùng lớp một cách ngẫu nhiên không làm mất điểm nào. Ở Δ = 5–60 s, khoảng chênh so với đối chứng là 12–14 điểm *[đo; 1 ca, 1 lần rút]*.
- **Chưa giải thích hết bước nhảy.** Kể cả khi cấm ±60 s, 1-NN vẫn đạt 68,2 % ở 5 lớp, cao hơn nhiều so với 42,9 % khi chia theo email. Phần còn lại có thể đến từ việc train và test cùng nằm trong một đoạn ghi vài phút, hoặc pool-all-* đơn giản là bài toán dễ hơn chia theo email *[suy luận]*.
- **Δ = 300 s không dùng để kết luận được.** Trong pool-all-overlap, mỗi lớp là khoảng 250 giây ghi liên tục. Cấm ±300 s gần như xóa hết cửa sổ cùng lớp, nên cả phép cấm (19,0 %) lẫn đối chứng (16,8 %) đều về mức ngẫu nhiên.
- **Bài toán 2 lớp gần như không bị ảnh hưởng** (99,4 → 96,6 % ở Δ = 300). Cơn và không cơn khác nhau rõ về phổ. Khi chia theo email, 1-NN năng lượng dải tần, DTDGC và EEGNet cũng đều đạt từ 95 % trở lên ở 2 lớp *[đo; 1 ca]*.
- pool-all-augment chọn cửa sổ ngẫu nhiên trên toàn bộ file, nên ít hàng xóm hơn và giảm ít hơn: ở Δ = 300, phép cấm còn 50,2 % so với 64,2 % của đối chứng cùng lớp.
- Giới hạn: chỉ đo trên 1-NN. Model sâu có thể học được đặc trưng tổng quát hơn, nhưng mục 5.2 cho thấy chúng không đạt điểm cao hơn 1-NN dưới cùng cách chia.

### 5.2 Thí nghiệm: EEGNet qua cùng runner

**Thiết lập:** `src/original/reproduction/author_run.py`, ca chb01, file kết quả trong `results/original/leakage_probes/chb01/runs`, 200 epoch, batch 32, nhiễu 0,1, test 500 giây (100 cửa sổ cho mỗi trong 5 nhóm gốc, gộp lại theo bài toán). EEGNet-8,2 chuẩn (1.650 tham số ở 2 lớp) chạy trên RTX 3050 của nhóm. Số DTDGC lấy từ các lần chạy trước trên Kaggle (Tesla T4), cùng runner và cùng thiết lập *[đo]*.

**Hai giới hạn của phép so sánh:**
- Với chia theo email, accuracy là trung bình 20 lần rút test. Với `pool-*`, chỉ có 1 lần rút (`src/original/reproduction/author_run.py:194`). Với 500 cửa sổ, sai số chuẩn của accuracy khoảng 1,5–2 điểm, và lớn hơn vì các cửa sổ không độc lập. Chênh lệch dưới khoảng 3 điểm nên coi là nhiễu. Ở 5 lớp, dao động giữa các seed còn lớn hơn (tới 8 điểm), nên ngưỡng nhiễu thực tế ở đó cao hơn. Mọi giá trị ± trong tài liệu là độ lệch chuẩn tổng thể (chia cho n).
- DTDGC và EEGNet chạy trên hai máy khác nhau. Phần "DTDGC chạy lại trên máy nhóm" bên dưới kiểm tra việc này.

Accuracy (%) 2 / 3 / 5 lớp, lr 1e-4, seed 7:

| Cách chia | DTDGC (1,41–1,44 triệu tham số) | EEGNet (1.650–2.037 tham số) |
|---|---|---|
| Chia theo email | 95,5 / 56,0 / 38,3 | 97,3 / 68,2 / 35,6 |
| pool-train-augment | 99,6 / 87,0 / 71,8 | 99,8 / 89,6 / 71,4 |
| pool-all-overlap | 96,8 / 97,2 / 88,6 | 98,4 / 98,6 / 82,4 |

Nguồn DTDGC: `results/original/reproduction/d_author_protocol_24cases/lr1e-4/chb01_*class.json` và `results/original/reproduction/e_split_leakage_chb01-08/results/<cách chia>/all/chb01_*class.json`.

EEGNet với 3 seed (7, 11, 13), cùng thiết lập. Seed đổi cả cách rút mẫu train lẫn cách chia ngẫu nhiên. Giá trị là trung bình ± độ lệch chuẩn, trong ngoặc là từng seed *[đo]*:

| Cách chia | 2 lớp | 3 lớp | 5 lớp |
|---|---|---|---|
| Chia theo email | 96,3 ± 0,7 (97,3 / 95,7 / 95,9) | 63,3 ± 3,6 (68,2 / 60,2 / 61,3) | 35,8 ± 1,2 (35,6 / 37,3 / 34,4) |
| pool-train-augment | 99,7 ± 0,2 | 89,6 ± 0,2 | 71,9 ± 0,5 |
| pool-all-overlap | 98,8 ± 0,3 | 99,0 ± 0,3 | 80,2 ± 1,7 (82,4 / 80,0 / 78,2) |

Seed 7 không phải trường hợp đặc biệt: kết luận giữ nguyên với cả 3 seed. Riêng ở 3 lớp chia theo email, giữa các seed chênh tới 8 điểm.

**EEGNet với lr 0,01, đúng lr của paper** (seed 7). Câu hỏi: nếu paper train baseline bằng lr 0,01, EEGNet có tụt điểm không? *[đo]*

| Cách chia | EEGNet lr 1e-4 (seed 7) | EEGNet lr 0,01 (seed 7) |
|---|---|---|
| Chia theo email | 97,3 / 68,2 / 35,6 | 97,8 / 69,2 / 37,8 |
| pool-train-augment | 99,8 / 89,6 / 71,4 | 99,8 / 89,4 / 77,6 |
| pool-all-overlap | 98,4 / 98,6 / 82,4 | 99,8 / 99,6 / 90,2 |

Với lr 0,01, EEGNet **tốt hơn** chứ không kém đi, và ở 5 lớp pool-all-overlap vượt cả DTDGC (90,2 so với 88,6). Giả thuyết "baseline của paper thấp vì dùng chung lr 0,01" vì vậy không đúng với EEGNet-8,2 chuẩn. Ngược lại, bản cài DTDGC không hội tụ với lr 0,01 (mục 1).

**DTDGC chạy lại trên máy nhóm** (RTX 3050), 5 lớp, lr 1e-4 *[đo]*:

| Cách chia | Seed 7 | Seed 11 | Seed 13 | Trung bình ± độ lệch chuẩn | So với Kaggle (seed 7) |
|---|---|---|---|---|---|
| pool-all-overlap | 87,0 | 84,0 | 79,2 | 83,4 ± 3,2 | 88,6 |
| Chia theo email | — | 41,9 | 38,9 | 40,4 ± 1,5 (seed 11, 13) | 38,3 |

Cùng seed 7, máy nhóm cho 87,0 %, Kaggle cho 88,6 %. Chênh 1,6 điểm, nhỏ hơn dao động giữa các seed (79,2–87,0). Vì vậy so số Kaggle với số chạy trên máy nhóm là chấp nhận được ở mức chính xác của tài liệu này.

**Đọc kết quả:**
- **Cả hai model đều tăng mạnh khi có rò rỉ.** Ở 3 lớp, DTDGC tăng 41,2 điểm, EEGNet tăng 30,4 điểm (seed 7). Ở 5 lớp, DTDGC tăng 50,3 điểm, EEGNet tăng 46,8 điểm.
- **Ở 5 lớp pool-all-overlap, thứ tự phụ thuộc vào lr và seed.** Với 3 seed và lr 1e-4, DTDGC 83,4 ± 3,2 % so với EEGNet 80,2 ± 1,7 %, chênh 3,2 điểm, nhỏ hơn biên độ giữa các seed của chính DTDGC (79,2–87,0). Với lr 0,01, EEGNet (1 seed) đạt 90,2 %, cao hơn DTDGC seed 7 1,6 điểm, cũng trong mức nhiễu. Ở 2 và 3 lớp, EEGNet ngang hoặc hơn trong mọi cấu hình.
- **Khoảng cách giữa DTDGC và EEGNet trong paper không xuất hiện.** Paper ghi chênh 11,7–25,5 điểm ở phần chữ và 9,65 điểm ở Bảng 9 (5 lớp). Khoảng cách này không xuất hiện ở bất kỳ cách chia, lr hay seed nào nhóm đã thử, với EEGNet chuẩn và cùng runner *[đo, 1 ca]*. Nguyên nhân còn lại có thể là cấu hình EEGNet khác (paper ghi 90,2 nghìn tham số) hoặc cách chia khác cho baseline, nhưng paper không cho thông tin để kiểm tra *[suy luận]*.

### 5.3 Khả năng học thuộc nhãn ngẫu nhiên

**Thiết lập:** lấy đúng 2.000 cửa sổ train 5 lớp của chb01 theo protocol email. Train mỗi model 200 epoch với lr 1e-4 (EEGNet chạy thêm với lr 0,01 để tách ảnh hưởng của tốc độ học), một lần với nhãn thật và một lần với nhãn xáo trộn ngẫu nhiên. Sau đó đo accuracy **trên chính tập train**. Nếu một model khớp được nhãn ngẫu nhiên, nó có đủ dung lượng để học thuộc từng mẫu (Zhang và cộng sự 2017 dùng cùng phép thử này) *[đo, RTX 3050]*.

| Model | Nhãn thật | Nhãn xáo trộn ngẫu nhiên | Loss cuối (nhãn xáo trộn) |
|---|---|---|---|
| DTDGC (1.436.328 tham số ở 5 lớp) | 100 % | **93,5 %** | 0,22 |
| EEGNet (2.037 tham số ở 5 lớp), lr 1e-4 | 77,7 % | **35,2 %** | 1,50 (mức ngẫu nhiên ln 5 ≈ 1,61) |
| EEGNet, lr 0,01 | 90,7 % | **45,7 %** | 1,41 |

Đoán ngẫu nhiên cho 20 %. Thời gian train: DTDGC khoảng 550 giây, EEGNet 56–85 giây mỗi lần.

**Đọc kết quả:**
- DTDGC khớp được 93,5 % nhãn vô nghĩa, tức nó có thể nhớ gần như từng mẫu train. EEGNet chỉ đạt 35,2 % với lr 1e-4 và 45,7 % với lr 0,01. Tăng lr giúp EEGNet khớp nhãn thật tốt hơn (90,7 %) nhưng vẫn không học thuộc được nhãn ngẫu nhiên. Vậy khác biệt nhiều khả năng nằm ở dung lượng của model, không chỉ ở tốc độ tối ưu *[suy luận từ đo; 1 ca, 1 seed]*.
- Dung lượng ghi nhớ lớn **không** biến thành lợi thế dưới rò rỉ. 1-NN năng lượng dải tần (không có tham số) và EEGNet lr 0,01 đều đạt điểm ngang hoặc cao hơn DTDGC (mục 5.1–5.2). Dưới rò rỉ, chỉ cần tra cửa sổ hàng xóm trên đặc trưng phổ đơn giản (1-NN) là đủ, không cần một model lớn.
- Khi chia sạch, dung lượng này là rủi ro. Model khớp được cả nhãn vô nghĩa thì cũng dễ khớp những đặc điểm riêng của vài cơn train, thay vì đặc điểm chung của cơn. Điều này phù hợp với việc DTDGC thua rõ nhất ở PS, nơi có ít dữ liệu nhất *[suy luận]*.
- Với nhãn thật, EEGNet ở lr 1e-4 chỉ khớp 77,7 % tập train, tức chưa học xong sau 200 epoch. Với lr 0,01, EEGNet khớp 90,7 % và cho kết quả test tốt hơn (mục 5.2).
- Phép thử này chỉ đo **khả năng khớp tập train**, không đo khả năng tổng quát hóa. Nó cho biết DTDGC *có thể* học thuộc, chứ chưa chứng minh nó *đã* học thuộc trong các lần chạy khác.

### 5.4 Benchmark sạch: đánh giá liên tục

Benchmark quét EEG liên tục và giữ các cơn sau để test. Ngưỡng và độ làm mượt được chọn theo kiểu bỏ ra một bệnh nhân. Độ nhạy đo ở 1 và 2 FA/h *[đo, results/comparison/chb_reports/eegnet_vs_dtdgc_3seeds.md]*:

| Kịch bản (số bệnh nhân) | DTDGC → EEGNet, 1 FA/h | DTDGC → EEGNet, 2 FA/h |
|---|---|---|
| PS (23) | 41,8 → 57,9 (+16,1; CI 95 % +6,8 đến +23,8; p = 0,011) | 54,4 → 79,3 (+24,9; p = 0,004) |
| CP (23) | +3,1 (CI chứa 0) | −2,7 (CI chứa 0) |
| FT60 (23) / FT180 (22) / FT300 (21) | −2,5 / −5,4 / −2,8 (CI chứa 0) | −3,1 / −0,2 / +1,8 (CI chứa 0) |

p là kiểm định Wilcoxon cặp trên độ nhạy từng bệnh nhân. CI là bootstrap theo bệnh nhân. Báo cáo không hiệu chỉnh cho 10 phép so sánh (5 kịch bản × 2 mức FA/h). Kết quả PS đã được ghi thành giả thuyết trước khi chạy hai seed mới, và trên hai seed mới riêng, p = 0,008 và 0,033, vẫn qua hiệu chỉnh Holm cho 2 phép thử. Xem [nhật ký ablation](../99-luu-tru/nhat-ky-benchmark-76-con-va-ablation.md).

AUC theo cửa sổ (trung bình 24 bệnh nhân, từng seed) thấp hơn ở DTDGC: PS 0,876–0,888 so với 0,906–0,924, CP 0,786–0,804 so với 0,838–0,845 *[đo từ các file kết quả từng bệnh nhân trong `results/04_chb_benchmark`]*.

Hai model dùng cùng công thức train (Adam, batch 32, cùng số epoch, không dừng sớm). EEGNet không được tinh chỉnh riêng. Với DTDGC, FT300 (59,4 %) vượt xa PS (41,8 %). Với EEGNet, PS ≈ FT300 (57,9 so với 56,6 %).

Có hai cách giải thích, chưa phân định được:
- **Thiếu dữ liệu:** PS chỉ có 800 cửa sổ train (400 mỗi lớp × 2 lớp, `src/benchmark/clean_benchmark.py:245`), quá ít cho 1,4 triệu tham số. FT được train trước trên nhiều bệnh nhân.
- **Learning rate:** PS dùng lr 1e-3, FT dùng 1e-4 (`src/benchmark/clean_benchmark.py:412-419`). Không có dừng sớm, lr 1e-3 có thể quá lớn với DTDGC.

Thí nghiệm phân định: chạy PS với lr 1e-4 và dừng sớm theo tập validation chia theo thời gian (mục 8).

### 5.5 Tổng hợp

| Nhận định | Bằng chứng | Mức chắc chắn |
|---|---|---|
| Dưới cách chia rò rỉ, điểm cao không đến từ kiến trúc; một phần lớn đến từ cửa sổ hàng xóm về thời gian | 1-NN không học đạt 89,6 % ở 5 lớp pool-all-overlap, ngang DTDGC; cấm láng giềng ±1 s còn 77,8 %, còn bỏ ngẫu nhiên cùng số cửa sổ cùng lớp vẫn 89,6 % | suy luận từ đo; 1 ca, 1 lần rút |
| Số liệu baseline trong paper không đáng tin | Phần chữ và Bảng 9 mâu thuẫn; không mô tả cách train; không tái lập được khoảng cách với EEGNet chuẩn | đo (paper) + đo (1 ca) |
| DTDGC có dung lượng ghi nhớ lớn hơn nhiều so với EEGNet, nhưng điều đó không giúp nó thắng khi rò rỉ | Mục 5.3; EEGNet lr 0,01 và 1-NN ngang hoặc hơn DTDGC ở 5 lớp | đo, 1 ca |
| Khi đánh giá liên tục, DTDGC thua ở PS | Mục 5.4, 23 bệnh nhân, 3 seed | đo |
| Nguyên nhân thua ở PS là thiếu dữ liệu hay lr | Chưa phân định | suy luận |
| Bước gộp qua kênh và lớp `project` làm hại kết quả | Chỉ có phân tích code | đoán, cần ablation |
| Bài toán 5 lớp chủ yếu đo khả năng nhận ra thời điểm ghi | Lớp tiền cơn gần mức ngẫu nhiên khi chia theo email, tăng mạnh khi rò rỉ | suy luận |

## 6. So với các bài cùng hướng

Các công trình dưới đây giải những bài toán khác nhau và dùng chỉ số khác nhau. Bảng này **không xếp hạng** chúng với DTDGC. Nó chỉ cho thấy chuẩn kiến trúc và chuẩn đánh giá của lĩnh vực.

| Công trình | Bài toán, chỉ số | Kiến trúc / nội dung | Cách chia | Kết quả | Mức kiểm chứng |
|---|---|---|---|---|---|
| Tang và cộng sự 2022 (ICLR) | Phát hiện cơn, AUROC | DCRNN, đồ thị khoảng cách và đồ thị tương quan động, tự giám sát | Tách bệnh nhân theo bộ chia chuẩn của TUSZ | AUROC 0,875 | Cần kiểm chứng nguồn thực tế |
| CG-MambaNet 2026 (arXiv, preprint) | Phát hiện cơn, AUC, báo động/giờ | CNN-GCN-Mamba, ma trận kề học được | Bỏ ra một bệnh nhân, CHB-MIT, 5 seed | AUC 0,815, khoảng 0,32 báo động/giờ | Cần kiểm chứng nguồn thực tế |
| SzCORE (Dan và cộng sự 2024, Epilepsia) | Khung chấm theo sự kiện | Chuẩn chấm: dung sai 30 s trước, 60 s sau, gộp sự kiện cách nhau dưới 90 s | Tách bệnh nhân và theo bệnh nhân | Ví dụ CHB-MIT: XGBoost theo bệnh nhân 87,4 % độ nhạy, 0,99 FP/ngày | Đọc từ nguồn; bảng số bị lỗi một phần khi trích |
| Ali và cộng sự 2024 (R. Soc. Open Sci.) | Phát hiện cơn, độ nhạy | So sánh các cách chia trên CHB-MIT | Ngẫu nhiên và theo bệnh nhân | Độ nhạy đoạn 91,9 % (ngẫu nhiên) so với 64–67 % (theo bệnh nhân) | Đọc từ nguồn |
| Brookshire và cộng sự 2024 (Front. Neurosci.) | Phát hiện cơn, accuracy | Rò rỉ theo đoạn, bộ Siena | Theo đoạn và theo bệnh nhân | 79,1 % so với 65,1 %; chỉ 27 % trong 63 bài tổng quan tránh rõ rò rỉ | Đọc từ nguồn |
| Del Pup và cộng sự 2025 (arXiv, preprint) | Bệnh lý, BCI | Hơn 100.000 model EEG | k-fold và bỏ ra N bệnh nhân | ShallowConvNet (< 100 nghìn tham số) tốt nhất khi tách bệnh nhân; T-ResNet (khoảng 1 triệu) thấp nhất ở bài AD và BCI | Đọc từ nguồn |
| Cuộc thi SzCORE 2025 (Dan, Shahbazinia, Kechris, Atienza; arXiv 2505.18191 v2, preprint) | Phát hiện cơn, chấm theo sự kiện SzCORE | 28 thuật toán của 19 đội, được train trên dữ liệu tùy chọn (CHB-MIT, Siena, TUSZ…) | Tập test riêng, chưa công bố: 65 bệnh nhân, 4.360 giờ, 398 cơn (Filadelfia, Đan Mạch) | F1 tốt nhất 32 % (SeizureTransformer: độ nhạy 37 %, độ chính xác 29 %, 1,34 báo sai/ngày); top 5 có độ nhạy 30–58 %, 1,3–14 báo sai/ngày; trung vị F1 khoảng 6 % (tính từ Bảng 1). Tác giả ghi nhận gần như mọi thuật toán tự báo điểm cao hơn nhiều so với kết quả trên tập test độc lập | Đọc phần đầu toàn văn bản v2. Tóm tắt bản v1 ghi F1 43 % (độ chính xác 45 %), bản v2 sửa thành 32 % |
| CBraMod (Wang và cộng sự 2025, ICLR) | Phát hiện cơn, balanced accuracy / AUC-PR / AUROC, cửa sổ 10 s | Mô hình nền, tiền huấn luyện trên TUEG | Giao thức của BIOT: train chb01–19, validation chb20–21, test chb22–23; 16 kênh lưỡng cực | CBraMod 0,740 / 0,369 / 0,889; LaBraM-Base 0,708 / 0,329 / 0,868; BIOT 0,707 / 0,328 / 0,876; EEGNet 0,566 / 0,191 / 0,805 | Đọc Bảng 8 từ toàn văn |
| Johny và Sankoorikal 2026 (arXiv 2611.26929, preprint) | Kiểm toán giao thức CHB-MIT của BIOT | Tái lập một bài MICCAI 2026 báo mức tăng 29,5–36,2 điểm AUROC khi thích nghi mô hình nền | Giao thức trên, cộng 5 vòng xoay bệnh nhân | Khi so khớp bộ phân loại tuyến tính, mức tăng còn −1,1 đến +5,7 điểm, không khoảng tin cậy nào loại trừ 0. Giao thức chỉ test trên 2 bệnh nhân, gán nhãn dương tính chỉ khi cửa sổ chứa điểm bắt đầu hoặc kết thúc cơn, 82 % cửa sổ dương tính trong test là bản trùng, 61 % cửa sổ thực sự trong cơn bị gán nhãn âm. Ít nhất 14 bài dùng giao thức này | Đọc tóm tắt và phần đầu toàn văn; các con số 82 % và 61 % lấy qua bản tóm tắt phần sau, cần kiểm chứng nguồn thực tế |
| Các bài phân pha tiền cơn khác trên CHB-MIT | Phân loại nhiều pha, accuracy theo cửa sổ | CNN thời gian + phổ (BSPC 2022); bài 4 giai đoạn (IJECE); CNN trên tín hiệu thô (Front. Neuroinform. 2018) | Chủ yếu chia trong cùng bản ghi | 86,25 % (3 khoảng con tiền cơn), 84,4 % (4 giai đoạn), 47,9 % (3 lớp: giữa cơn, tiền cơn, trong cơn) | Chỉ đọc đoạn trích từ kết quả tìm kiếm, cần kiểm chứng nguồn thực tế |
| Dự đoán cơn theo từng bệnh nhân bằng đồ thị (CLEP, IEEE; MS-SSA-HGCN, KBS 2026) | Dự đoán cơn, độ nhạy và FPR/h | Đồ thị động hoặc phân cấp, kết hợp phổ | Theo từng bệnh nhân | CLEP: độ nhạy 96,7 %, 0,072 lần/giờ. MS-SSA-HGCN: AUC 0,935, 0,071 lần/giờ | Trang IEEE và ScienceDirect chặn truy cập; chỉ có đoạn trích, cần kiểm chứng nguồn thực tế |

Nhận xét:
- **Về kiến trúc,** các bài graph trong bảng dùng đồ thị phụ thuộc dữ liệu (tương quan hoặc học được). DTDGC-SSFFN dùng đồ thị cố định theo montage và cửa sổ 1 giây.
- **Về đánh giá,** chuẩn hiện nay là chấm theo sự kiện trên EEG liên tục, báo cáo độ nhạy kèm số báo động sai theo thời gian (SzCORE), và tách bệnh nhân hoặc tách theo thời gian. Paper chỉ báo accuracy theo cửa sổ trên tập test cân bằng 500 giây.
- **Với dự đoán cơn,** chuẩn từ Maiwald và cộng sự (2004) dùng đặc trưng độ nhạy theo tỉ lệ dự đoán sai, có định nghĩa khoảng xuất hiện cơn (SOP) và khoảng báo trước (SPH), và so với một bộ dự đoán ngẫu nhiên *(Cần kiểm chứng nguồn thực tế: chưa đọc toàn văn)*. Hai đợt tìm kiếm không thấy bài nào khác báo cáo phân pha tiền cơn đạt 97–99 %. Các bài phân pha khác trên CHB-MIT đạt 84–86 % khi chia trong cùng bản ghi và 47,9 % ở một bài CNN 3 lớp; chưa thấy bài nào phân pha mà dùng giao thức tách thời gian hoặc tách bệnh nhân.
- **Khi đánh giá sạch, mặt bằng của lĩnh vực thấp hơn nhiều so với con số trong các bài chia theo cửa sổ.** Thuật toán tốt nhất của cuộc thi SzCORE 2025 chỉ đạt F1 32 % trên 4.360 giờ EEG liên tục, và các đội đều tự báo điểm cao hơn mức đo được trên tập test độc lập. Khoảng cách giữa điểm DTDGC báo cáo và điểm nhóm đo được thuộc cùng một hiện tượng.
- **EEGNet trong bảng của CBraMod không mâu thuẫn với kết quả của nhóm.** Balanced accuracy 0,566 của EEGNet ở đó đo trên giao thức của BIOT: chỉ 2 bệnh nhân test, khoảng 1,5 % cửa sổ dương tính, ngưỡng mặc định. AUROC của EEGNet vẫn đạt 0,805, cách CBraMod 8 điểm. Johny và Sankoorikal (2026) chỉ ra giao thức này gán nhãn sai phần lớn cửa sổ trong cơn và nhân bản cửa sổ dương tính trong test. Vì vậy thứ hạng giữa các model trên giao thức đó chưa đủ để kết luận model nhỏ yếu hơn.
- **Hướng kiểm toán của nhóm có tiền lệ gần đây:** Brookshire 2024, Ali 2024, Johny và Sankoorikal 2026, cùng báo cáo SzCORE 2025. Điểm riêng của nhóm là đo trực tiếp phần điểm do cửa sổ sát nhau tạo ra (phép thử loại cửa sổ gần có đối chứng) và mổ xẻ kiến trúc của một paper cụ thể.
- **Kết quả của nhóm khớp hướng với Del Pup 2025:** model lớn tổng quát hóa kém hơn khi tách bệnh nhân. Nhưng mục 5.2 cho thấy dưới rò rỉ, model nhỏ cũng đạt điểm rất cao. Vì vậy không nên phát biểu "model lớn thắng khi rò rỉ" như một quy luật chung.

## 7. Đánh giá tổng quan

**Thang đánh giá.** *Tốt*: có cơ sở và có bằng chứng thực nghiệm sạch ủng hộ. *Khá*: có cơ sở lý thuyết, chưa có bằng chứng sạch. *Yếu*: có lỗi đã chỉ ra được trong code hoặc trong số liệu. *Không đạt*: không đáp ứng chuẩn tối thiểu của lĩnh vực.

| Tiêu chí | Thuộc về | Đánh giá | Lý do |
|---|---|---|---|
| Ý tưởng từng khối | Thiết kế paper | Khá | Cổng kênh, lọc không gian, CWT theo dải, đồ thị theo vị trí điện cực đều có cơ sở; chưa có ablation sạch |
| Đồ thị "dynamic" | Thiết kế paper | Yếu | Ma trận kề cố định; tên gọi gây hiểu nhầm |
| Cửa sổ 1 giây cho bài toán tiền cơn | Thiết kế paper | Yếu | Thông tin tiền cơn ở thang phút; lớp tiền cơn gần mức ngẫu nhiên khi chia theo email |
| Gộp qua kênh ở nhánh phổ | Thiết kế paper (max) và bản cài (trung bình) | Yếu | Bỏ thông tin vị trí mà đồ thị khai thác |
| Lớp `project` 1,15 triệu tham số, fusion ghép hai trục khác nghĩa | Bản cài | Yếu | Phân tích code; ảnh hưởng chưa đo |
| Protocol đánh giá | Paper | Không đạt | Không đánh giá liên tục, không FA/h, không seed; con số 5 lớp không tái lập được |
| Baseline | Paper | Không đạt | Hai bộ số mâu thuẫn; không mô tả cách train |
| Khả năng tái lập | Paper | Yếu | Không có code; thiếu lưới CWT, cấu hình ModernTCN, cách rút test |

**Kết luận:** DTDGC-SSFFN là một tổ hợp có cơ sở của các ý tưởng quen thuộc. Nhưng chưa có bằng chứng sạch nào cho thấy nó tốt hơn một baseline nhỏ. Bằng chứng mạnh nhất của paper (Bảng 1, 3, 9) đều nằm dưới một protocol mà nhóm chưa tái lập được ở 3 và 5 lớp, và dưới protocol rò rỉ mà nhóm dựng lại, cả EEGNet lẫn một bộ 1-NN không có tham số học cũng đạt điểm ngang DTDGC.

## 8. Đề xuất cho nhóm

Xếp theo giá trị trên mỗi giờ chạy. Mỗi mục ghi trước dự đoán sẽ xác nhận hoặc bác bỏ.

| # | Thí nghiệm | Ở đâu | Dự đoán và ý nghĩa |
|---|---|---|---|
| 1 | EEGNet, DTDGC và 1-NN năng lượng dải tần qua cùng runner trên chb01–08, 3 cách chia, 3 seed | Kaggle, hoặc máy nhóm sau khi tải thêm dữ liệu chb02–08 | 1-NN và EEGNet ≥ DTDGC ở 2–3 lớp trong ít nhất 6/8 ca: củng cố kết luận 1–2 với n = 8 |
| 2 | PS với lr 1e-4 và dừng sớm theo validation chia thời gian | Kaggle | PS của DTDGC lên gần mức FT300 (khoảng 59 %): lr là nguyên nhân chính, không phải thiếu dữ liệu |
| 3 | Ablation trên benchmark sạch: max theo kênh, bỏ `project` và giữ trục kênh, global pooling trước bộ phân loại | Kaggle | Thu hẹp ít nhất một nửa khoảng cách 16 điểm ở PS: lỗi nằm ở bản cài |
| 4 | Chỉ nhánh không gian, chỉ nhánh phổ, trên benchmark sạch | Kaggle | Chỉ nhánh không gian ≈ EEGNet: nhánh phổ và fusion là gánh nặng |
| 5 | Cửa sổ 1 giây so với 10 giây, bài toán 5 lớp, chia theo email | Máy nhóm | 10 giây đưa độ nhạy tiền cơn lên rõ trên mức ngẫu nhiên: ủng hộ mục 3.1 |
| 6 | Thêm TCN và DeepConvNet qua cùng runner | Kaggle | Kiểm tra lại toàn bộ Bảng 9 của paper |
| 7 | Chấm theo sự kiện theo định dạng SzCORE | Máy nhóm | Cho phép so với các bài khác trên cùng đơn vị |

Câu gợi ý cho phần tái lập, cần xác nhận lại trên nhiều ca trước khi dùng: *"Trên chb01, khi cắt cửa sổ chồng lấn trước rồi mới chia train/test, DTDGC-SSFFN (1,4 triệu tham số), EEGNet (1.650 tham số) và một bộ láng giềng gần nhất không có tham số trên năng lượng dải tần đều đạt 97–99 % ở bài toán 2–3 lớp; chỉ cấm khoảng 3 cửa sổ train sát nhất quanh mỗi cửa sổ test đã làm bộ láng giềng gần nhất mất 12 điểm ở bài toán 5 lớp. Khi đánh giá liên tục, DTDGC-SSFFN thua EEGNet ở kịch bản train riêng từng bệnh nhân, và khoảng cách với baseline trong bài gốc không tái lập được."*

## 9. Giới hạn của tài liệu

- Thí nghiệm ở mục 5.1–5.3 chỉ dùng 1 ca (chb01). EEGNet lr 1e-4 có 3 seed, DTDGC 5 lớp có 3 seed, còn EEGNet lr 0,01 và 1-NN chỉ có seed 7. Kết luận 1–3 cần mở rộng ra nhiều ca (đề xuất 1).
- Bản cài là của nhóm. Mục 3 đã tách lỗi của thiết kế paper với lỗi của bản cài, nhưng chưa có ablation để đo ảnh hưởng của từng lỗi.
- Các mục Experiment setup và Results của paper được đọc trực tiếp. Các công thức (Eq. 1–20) được đọc qua một công cụ tóm tắt; Eq. 11–12 bị lỗi định dạng trong bản nguồn.
- Một số công trình ở mục 6 là preprint hoặc chỉ đọc qua đoạn trích, và đã được đánh dấu. Trang IEEE và ScienceDirect chặn truy cập tự động, nên số liệu của CLEP và MS-SSA-HGCN chưa được đối chiếu với toàn văn.

## Nguồn

- Ma và cộng sự (2026). *Complex & Intelligent Systems*. https://doi.org/10.1007/s40747-026-02358-5 (Bảng 3–9 và các mục Experiment setup, Results đọc ngày 17/12/2026)
- Tang và cộng sự (2022). ICLR. https://iclr.cc/virtual/2022/poster/7027
- Dan và cộng sự (2024). SzCORE. *Epilepsia*. https://doi.org/10.1111/epi.18113
- Ali và cộng sự (2024). *R. Soc. Open Sci.* 11(5):230601. https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11286169/
- Brookshire và cộng sự (2024). *Front. Neurosci.* https://www.ncbi.nlm.nih.gov/pmc/articles/PMC11099244/
- Del Pup và cộng sự (2025). arXiv 2505.13021 (preprint).
- CG-MambaNet (2026). arXiv 2606.08226 (preprint).
- Dan, Shahbazinia, Kechris, Atienza (2025, bản v2 2026). Quantifying the Generalization Gap in Seizure Detection: A Large-Scale Empirical Benchmark via the SzCORE Challenge. arXiv 2505.18191 (preprint).
- Wang và cộng sự (2025). CBraMod: A Criss-Cross Brain Foundation Model for EEG Decoding. ICLR 2025. arXiv 2412.07236 (Bảng 8 đọc ngày 18/12/2026).
- Johny, Sankoorikal (2026). Large Reported CHB-MIT Adaptation Gains Disappear with Pretrained Encoders and Matched Probes. arXiv 2611.26929 (preprint).
- CNN-based classification of epileptic states for seizure prediction using combined temporal and spectral features (2022). *Biomed. Signal Process. Control*. https://www.sciencedirect.com/science/article/abs/pii/S1746809422009739
- Seizure stage detection of epileptic seizure. *IJECE*. https://ijece.iaescore.com/index.php/IJECE/article/viewFile/33645/17299
- *Front. Neuroinform.* (2018). https://doi.org/10.3389/fninf.2018.00095
- CLEP: Contrastive Learning for Epileptic Seizure Prediction Using a Spatio-Temporal-Spectral Network. IEEE. https://ieeexplore.ieee.org/document/10272683/
- MS-SSA-HGCN (2026). *Knowledge-Based Systems*. https://www.sciencedirect.com/science/article/abs/pii/S0950705126001723
- Maiwald và cộng sự (2004). *Physica D* 194:357.
- Zhang và cộng sự (2017). Understanding deep learning requires rethinking generalization. ICLR.
- Kết quả và script các thí nghiệm mới (EEGNet, 1-NN, học thuộc nhãn, DTDGC chạy lại): `results/original/leakage_probes/chb01/runs`, `scripts/original/leakage_probes`.
- Code và kết quả của nhóm: `src/original/model.py`, `src/original/spectral_graph.py`, `src/original/reproduction/author_run.py`, `src/benchmark/clean_benchmark.py`, [mục lục kết quả](../../results/README.md), [Tiến độ hiện tại](../00-tien-do/tien-do-hien-tai.md).
