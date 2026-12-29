# Kiến trúc `tri`: mạng ba nhánh

Cập nhật 29/12/2026. Đây là **ứng viên kiến trúc của bài**, chưa chốt. Các số đi kèm là số tạm.

- Mã: [three_branch.py](../../src/spectral/three_branch.py) (mạng), [features.py](../../src/spectral/features.py) (đặc trưng), [bands.py](../../src/spectral/bands.py) (phổ).
- Số mới nhất: [tri_summary.md](../../results/spectral/tri_summary.md), sinh lại được bằng một lệnh.
- Quá trình thử và quy tắc chọn: [thử nghiệm mạng ba nhánh](thu-nghiem-mang-ba-nhanh-2026-12-29.md).

## Ý tưởng

Mỗi giây, mạng trả lời ba câu hỏi về EEG và lấy trung bình ba câu trả lời:

1. **Phổ hiện tại trông thế nào?**
2. **Phổ đang khác bình thường của chính người này bao nhiêu?**
3. **Dạng sóng có đang lặp đi lặp lại không?**

Cả ba câu đều được hỏi với mọi người bệnh; không có nhánh nào dành riêng cho một bộ dữ liệu. Tới nay câu 2 mới có ích rõ trên CHB-MIT, câu 3 trên Helsinki, và mỗi bộ được train riêng. Vì vậy [chưa được gọi `tri` là mạng chung](../01-tai-lieu-lien-quan/tinh-moi-va-muc-tieu-cua-tri-2026-12-29.md).

## Sơ đồ

```
EEG 18 kênh, 128 Hz
 ├─ phổ 10 dải (2,5 giây) ──┬────────────────► nhánh 1: phổ ─────────────► logit 1 ┐
 │                          ├─ trừ nền 900 giây ► nhánh 2: phổ + thay đổi ► logit 2 ├─ trung bình ─► W-EWMA ─► ngưỡng
 └─ độ lặp lại (16 giây) ───┴────────────────► nhánh 3: phổ + lặp lại ───► logit 3 ┘
```

Mọi bước chỉ dùng quá khứ.

## Ba loại đầu vào

| Đầu vào | Cách tính | Số cho mỗi kênh, mỗi giây |
|---|---|---:|
| **Phổ** (`power`) | Hai cửa sổ Hann 2 giây lệch nhau 0,5 giây; năng lượng trung bình trong 10 dải từ 0,5 đến 45 Hz; chia theo độ lệch chuẩn của tập train rồi lấy log | 20 |
| **Thay đổi** (`change`) | Phổ trừ nền của chính người đó. Nền là trung bình trượt của log năng lượng trong quá khứ, hằng số thời gian 900 giây, không cần nhãn | 20 |
| **Lặp lại** (`rep`) | Lấy 1, 2 và 4 giây gần nhất làm mẫu, tìm mẫu đó trong phần trước của 16 giây bằng tương quan chuẩn hóa. Giữ mức khớp cao nhất và mức khớp thấp nhất trong ba phần quá khứ; tính trên tín hiệu và sai phân của nó, ở 64 Hz | 12 |

Biên các dải (Hz): 0,5; 2; 4; 6; 8; 10; 13; 17; 23; 30; 45.

## Một nhánh

Ba nhánh có cùng cấu trúc và không dùng chung tham số.

| Bước | Kích thước ra | Tham số |
|---|---|---:|
| BatchNorm trên F đặc trưng | 18 × F | 2F |
| Lớp tuyến tính dùng chung cho mọi kênh, GELU | 18 × 16 | 16F + 16 |
| Nối 18 kênh, dropout 0,5, lớp tuyến tính, GELU | 32 | 9.248 |
| Dropout 0,2, lớp tuyến tính | 1 logit | 33 |

| Nhánh | Đầu vào | F | Tham số |
|---|---|---:|---:|
| 1 | Phổ | 20 | 9.657 |
| 2 | Phổ + thay đổi | 40 | 10.017 |
| 3 | Phổ + lặp lại | 32 | 9.873 |
| **Tổng** | | | **29.547** |

DTDGC có 1.414.821 tham số, nhiều hơn khoảng 48 lần.

## Hàm mất mát

Với logit ba nhánh z₁, z₂, z₃ và nhãn y:

L = BCE(trung bình z, y) + ⅓ · [BCE(z₁, y) + BCE(z₂, y) + BCE(z₃, y)]

Phần thứ hai buộc nhánh nào cũng phải tự phát hiện được cơn.

## Cách train

Tối đa 128 giây nền và 128 giây cơn từ mỗi ca nguồn, lấy từ phần trước hết cơn đầu.

| Công thức | Epoch | Batch | Tối ưu | Trọng số lớp cơn | Lật trái phải | Dùng cho |
|---|---:|---:|---|---|---|---|
| `bench` | 15 | 32 | Adam 1e-3 | Không | Không | So với DTDGC và baseline |
| `ours` | 30 | 64 | AdamW + OneCycle, đỉnh 2e-3 | Có | Có | Ablation |

Bảng cuối của bài sẽ dùng [nested validation](../02-benchmark/nested-validation-2026-12-29.md): mỗi mạng tự chọn tốc độ học và số epoch trên cùng một lưới, không nhìn người test.

## Sau mạng: chuẩn hóa điểm số

Điểm trung bình đi qua **W-EWMA** (hằng số 900 giây, khởi tạo 300 giây), giống mọi mạng khác trong bảng so. W-EWMA không phải phần mới của `tri`. Bản có cổng SARON mà GVHD gợi ý **chưa được dùng**; xem [kết hợp chuẩn hóa](ket-hop-chuan-hoa-2026-12-29.md).

## Kế thừa gì từ DTDGC-SSFFN

| Phần của paper gốc | Trong `tri` |
|---|---|
| Nhánh phổ nhiều dải tần theo từng kênh | Giữ ý, đổi wavelet 5 dải thành 10 dải Hann, lấy log |
| Ghép nhiều nguồn thông tin | Giữ ý, đổi cross-attention thành ba nhánh có hàm mất mát riêng |
| Nhánh sóng thô | Bỏ. Thử đưa vào lại thì điểm không đổi |
| Hai đồ thị cố định giữa các kênh | Bỏ. Nối thẳng 18 kênh |
| | **Thêm** so với nền của người bệnh |
| | **Thêm** độ lặp lại của dạng sóng |

`tri` không có khối đồ thị, nên người phản biện có thể hỏi nó còn là bản cải tiến của DTDGC không. Hướng trả lời đang chuẩn bị: [gắn hai nhánh mới vào chính DTDGC](thu-nghiem-gan-vao-dtdgc-2026-12-29.md).

## Kết quả tạm

| | CHB-MIT, 23 người | Helsinki, 46 bé có cơn |
|---|---|---|
| S của `tri`, công thức `bench` | **77,6** | **45,0** |
| Hơn DTDGC | +7,0 (0,6 đến 13,3) | +10,0 (1,4 đến 18,6), chỉ seed 7 |
| Bỏ nhánh thay đổi (`ours`) | −7,0 (−12,5 đến −1,6) | +1,0 (−2,5 đến 4,6) |
| Bỏ nhánh lặp lại (`ours`) | −1,2 (−3,5 đến 1,1) | −10,5 (−16,8 đến −4,1) |
| Bỏ nhánh phổ (`ours`) | +0,3 (−2,8 đến 3,5) | +0,2 (−5,0 đến 5,3) |

S là độ nhạy trung bình theo người (%) ở 0,5, 1 và 2 báo giả/giờ. Trong ngoặc là khoảng 95% theo người.

**Còn hở:**

- Trên CHB-MIT chưa hơn chắc EEGNet, DeepConvNet và TCN.
- Nhánh phổ riêng chưa cho thấy ích lợi.
- CHB-MIT và Helsinki đã dùng khi thiết kế. Siena chưa xác nhận phần hơn so với mạng phổ (+1,2; −10,8 đến 13,2).
- Hai người ở CHB-MIT (chb06, chb14) và 8 trên 46 bé Helsinki (seed 7) chưa phát hiện được cơn nào ở cả ba mức.
- Chạy từng giây một thì `tri` chậm hơn DTDGC một chút (15,3 so với 11,9 mili giây), dù nhỏ hơn 48 lần.

**Không được viết:** "đầu tiên" cho việc so với nền, đo lặp lại hay dùng cho nhiều lứa tuổi; "tốt nhất trên Helsinki"; "dùng được trong lâm sàng".

## Dùng mạng trong mã

`x` là một bản ghi liên tục, kích thước (số giây, 18, 128), đơn vị micrôvôn, đã lọc và hạ xuống 128 Hz như `scripts/spectral/stream_cache.py` (tệp `_x.npy` lưu micrôvôn nhân 10). Các bản ghi rời nhau phải gọi riêng, vì nền bắt đầu lại từ đầu mỗi bản ghi.

```python
import torch
from src.spectral.features import extract
from src.spectral.three_branch import ThreeBranchNet, branch_loss

power, back, rep = (torch.from_numpy(v).float() for v in extract(x))
net = ThreeBranchNet()
loss = branch_loss(net.each(power, back, rep), y)
score = net.eval()(power, back, rep)
```

`net.scale` phải đặt bằng độ lệch chuẩn của tín hiệu trên tập train; hàm `fit` trong `three_branch_study.py` làm sẵn việc này.

## Chạy lại thử nghiệm

`STREAM` là thư mục EEG liên tục do `stream_cache.py` tạo, `FEAT` là thư mục đặc trưng, `BACK` là thư mục nền, `OUT` là nơi ghi điểm.

```pwsh
python scripts/spectral/channel_mixing_study.py features --data STREAM --out FEAT
```
```pwsh
python scripts/spectral/repetition_study.py --data STREAM --back FEAT --out OUT --names
```
```pwsh
python scripts/spectral/three_branch_study.py --data FEAT --back BACK --out OUT --names tri --recipe bench
```

Lệnh thứ hai để trống `--names` để chỉ tính đặc trưng, không train. Nó đọc các tệp `_power.npy` ngay trong `--data`, nên đặt `FEAT` bên trong `STREAM`.

Test: `tests/test_three_branch.py` và `tests/test_repetition.py`. Các test này kiểm tra số tham số, tính chỉ dùng quá khứ, người test không lọt vào train, và mã trong `src` cho cùng đặc trưng với các tệp đã dùng để ra số.
