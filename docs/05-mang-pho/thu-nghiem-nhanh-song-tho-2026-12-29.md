# Thay nhánh phổ tuyệt đối bằng nhánh sóng thô

29/12/2026. Mục 1 và 2 viết **trước khi có số**. Mã: `scripts/spectral/raw_branch_study.py`.

## 1. Vì sao thử

Trong [mạng ba nhánh `tri`](thu-nghiem-mang-ba-nhanh-2026-12-29.md), bỏ nhánh phổ tuyệt đối không làm mất điểm trên bộ nào. Paper gốc gộp hai nguồn: sóng thô và phổ. Bản `raw_tri` giữ nguyên hai nhánh "so với nền" và "lặp lại" của `tri`, thay nhánh thứ nhất bằng phần trích đặc trưng sóng thô của EEGNet. Cách gộp logit, hàm mất mát, nhãn và công thức train không đổi.

## 2. Quy tắc

3 seed, CHB-MIT bỏ từng người, Helsinki 10 nhóm bé, so ghép cặp với `tri` cùng công thức.

- **Thay `tri` bằng `raw_tri`** khi S trung bình không giảm ở bộ nào **và** ít nhất một bộ tăng với khoảng 95% trên 0.
- Ngược lại giữ `tri`, vì `tri` không cần sóng thô và rẻ hơn.
- Chạy một lần, không chỉnh nhánh sóng thô sau khi thấy số.

## 3. Kết quả

Công thức mạng phổ, 3 seed. Số: `results/spectral/three_branch/` (`raw_tri`).

| Bộ | `tri`, S | `raw_tri`, S | Chênh (khoảng 95%) | Từng seed |
|---|---:|---:|---|---|
| CHB-MIT | 78,3 | **78,5** | +0,2 (−1,0 đến 1,4) | 0,4; −0,9; 2,9 |
| Helsinki | **48,1** | 47,5 | −0,5 (−2,3 đến 1,3) | −3,2; −0,3; −0,1 |

## 4. Kết luận

- **Giữ `tri`** theo quy tắc: Helsinki giảm nhẹ, không bộ nào tăng chắc.
- Khoảng tin cậy hẹp quanh 0, nên khi đã có nhánh nền và nhánh lặp lại, nhánh thứ nhất dùng sóng thô hay phổ **gần như không khác nhau**. Điều này khớp với kết quả bỏ nhánh phổ ở [mục 8 của mạng ba nhánh](thu-nghiem-mang-ba-nhanh-2026-12-29.md).
- Đây là kết quả của phần trích đặc trưng EEGNet, chưa phải của mọi cách học từ sóng thô.
