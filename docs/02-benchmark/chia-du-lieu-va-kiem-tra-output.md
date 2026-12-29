# Chia dữ liệu và kiểm tra kết quả CHB-MIT, Helsinki

**Câu hỏi chính:** nếu chỉ có một ít dữ liệu từ mỗi ca nguồn, mô hình có nhận ra cơn trên bệnh nhân mới không? Hai bộ dữ liệu có nhóm huấn luyện riêng. Xem `protocol`, `prepare`, `fold` trong [clean_benchmark.py](../../src/benchmark/clean_benchmark.py).

## Chọn dữ liệu theo bệnh nhân và theo thời gian

Áp dụng [quy tắc cách ly người đích](../01-tai-lieu-lien-quan/danh-gia-cp-va-hoc-kenh-eeg.md) từ lúc lập danh sách nguồn đến khi chọn ngưỡng cho thí nghiệm xác nhận. [First/Multi](cp-first-vs-multi.md) thay đổi cách chọn cơn nguồn. Lưu cache và output riêng theo protocol, seed và ngữ cảnh, kèm danh sách mốc thực lấy theo người, EDF, cơn và lớp.

- **CHB-MIT:** 24 mã ca, 23 người. Loại cả `chb01` và `chb21` khỏi nguồn khi một trong hai là đích. Mỗi ca nguồn chỉ cung cấp phần từ đầu file EDF chứa cơn đầu đến hết cơn đó. Ở đích, cả ba chế độ chấm trên phần còn lại của file này và các EDF tiếp theo theo manifest. Các file trước đó và cơn đầu không nằm trong test. Mốc bắt đầu test cần nhãn cơn đầu. Xem [lưu ý nhãn chb24](../03-paper-goc/kiem-ke-nhan-chb-va-helsinki.md).
- **Helsinki:** chỉ chấm giây đủ ba nhãn, ít nhất hai phiếu dương là cơn. Nếu có thể lấy đoạn đầu gồm nền và cơn mà vẫn còn cơn phía sau, dùng phần sau cho cả ba chế độ. Nếu không, chỉ chấm CP trên toàn bộ phần có nhãn, kể cả trẻ không có cơn. `protocol()` xác định riêng đoạn dùng khi trẻ này làm nguồn cho fold khác.
- **CP (cross-patient):** `sampled` chọn tối đa 128 mốc mỗi lớp trên mỗi **mã ca** nguồn, không hoàn lại. Không bảo đảm cân bằng hai lớp hay đồng đều theo người. `chb01` và `chb21` đều có thể làm nguồn cho bệnh nhân thứ ba. Mô hình và bộ chuẩn hóa của fold đích chỉ học trên nguồn. Xem riêng [giới hạn khi chọn ngưỡng](hieu-chinh-nguong-fa.md).
- **PS (patient-specific):** học trên đoạn đầu của chính ca đích, lấy 400 mẫu mỗi lớp. Khi thiếu, lặp mẫu và thêm nhiễu vào bản sao. Đây là chế độ đối chứng của benchmark nhị phân, khác [tái lập theo email](../03-paper-goc/ket-qua-tai-lap-chb24.md).
- **FT (fine-tuning):** giữ bộ chuẩn hóa CP, tinh chỉnh trọng số với 60, 180 hoặc 300 mốc một giây có nhãn từ đoạn đầu của đích. Các tập lồng nhau, ưu tiên tỷ lệ 1:1, bù bằng lớp còn lại nếu thiếu. Bỏ ca không đủ ngân sách. Với context 5 giây, số mốc có nhãn khác tổng số giây tín hiệu đầu vào.
- **Chấm điểm:** khởi động lại làm trơn và gộp cảnh báo ở biên file hoặc khoảng trống nhãn. Mẫu số FA/h là thời gian nền có nhãn. So sánh từng cặp trên cùng `case_ids` và khoảng test.

## Khi nhận output notebook

1. Đối chiếu `case`, `subject`, `cross_patient_sources`, `source_cap`, `seed`, `smoke`, `channels` và `test_files` trong JSON từng ca. Kiểm tra đủ cặp JSON và `_probs.npz`, không trùng ca, không lẫn pilot. Đối chiếu `coverage.json` nếu có.
2. Với V1 + Channel Conv, kiểm tra `arch=dtdgc`, `temporal=multiscale`, `context_s=5`, `readout=channel_conv`. Kiểm tra thêm `stem` và `context` nếu có cấu hình ghi đè. Một mình `readout` không xác định V1.
3. Kiểm tra nguồn cache theo bộ dữ liệu, seed, `source_cap` và `context_s`. `prepare()` bỏ qua cache đã tồn tại theo mã ca. `fold()` cũng bỏ qua khi đã có JSON. Tên thư mục không chứng minh cấu hình đúng.
4. Kiểm tra độ dài, giá trị hữu hạn, nhãn, thứ tự block và sự hiện diện của logits trong NPZ. So sánh cùng phiên bản chấm điểm, báo cả số người đủ điều kiện và FA/h thực tế. Tra [thư mục kết quả](../../results/README.md).

## Phụ lục lịch sử: pilot và quy trình Kaggle cũ

Các đường dẫn `results/full_benchmark/` dưới đây thuộc đợt chạy trước khi đổi cấu trúc thư mục. Không dùng trạng thái hàng đợi cũ để quyết định gửi lại job.

| Dataset | Evidence | Outcome |
| --- | --- | --- |
| CHB-MIT | `results/full_benchmark/local_chb_pilot` | Local CUDA smoke run saved three JSON/NPZ pairs and a summary. Both `chb01` and `chb21` used only `chb02` as CP source and produced all three FT budgets. `chb02` produced FT60 and FT180; its 212-second prefix cannot supply FT300. |
| Helsinki | [Kaggle pilot v2](https://www.kaggle.com/code/adonis122/dtdgc-full-helsinki-pilot), `results/full_benchmark/kaggle_helsinki_pilot_v2/results` | `coverage.json` lists both expected cases with no failures. Both `eeg13` and `eeg66` produced CP, PS, and all three FT budgets. Saved finite probability arrays align with 64 labeled test seconds per case. |

Pilots use reduced training and a truncated test interval; their scores do not estimate benchmark performance. The manifest audit found 24 CHB-MIT case IDs (23 people) and 79 Helsinki recordings. Header checks found all required montage channels on the 474 CHB-MIT evaluation EDFs and all 79 Helsinki EDFs. The Helsinki label inventory has 33 recordings without a consensus seizure and 39 recordings eligible for a chronological PS split before applying the FT budget checks.

### Full runs and collection (historical)

The verified staged directories under `results/full_benchmark/stage` cover 24 CHB-MIT folds in four shards and 79 Helsinki folds in ten shards, each exactly once. Each shard prepares the entire source cohort. A shard's `coverage.json` must be checked against the per-case JSON/NPZ pairs; Kaggle's `COMPLETE` status alone does not establish that every fold passed.

Example commands from the original Kaggle submission:

```powershell
kaggle kernels push -p results/full_benchmark/stage/dtdgc-full-helsinki-1of10 --accelerator NvidiaTeslaT4 --timeout 43200
kaggle kernels status adonis122/dtdgc-full-helsinki-1of10
```

Collect outputs into a distinct directory per shard, using `--page-size 200` for the output listing. When all shards are downloaded, check expected IDs, empty failure lists, non-smoke configuration, finite probability arrays, and identical held-out labels across models inside each fold. Combine the case JSON/NPZ pairs into one directory per dataset, then run `python -m src.benchmark.clean_benchmark summary --dataset <chb|helsinki> --cache <cache-dir> --out <combined-dir>`. Do not include pilot files in those directories.
