# Rà soát: ai đã chuẩn hóa điểm số trong phát hiện cơn động kinh?

21/12/2026 · Nguồn tìm: Google Scholar, Europe PMC/PubMed, OpenAlex, arXiv, Crossref và tìm web.

## Kết luận

**Ý tưởng cốt lõi đã có từ năm 2013, nên không được viết là "novel".** Temko et al. (2013) đã chỉnh xác suất đầu ra của bộ phân loại theo mức nền gần đây của chính bệnh nhân, không cần nhãn và chỉ dùng quá khứ. Nhóm này đã dùng lại bước đó cho mạng sâu trong các bài năm 2018, 2023 và 2024.

Phần còn là của ta: công thức cụ thể, và đánh giá trên nhiều kiến trúc học sâu ở mức báo động cố định. Trong phạm vi đã tìm, chưa thấy bài nào làm đúng tổ hợp này. Điều đó không chứng minh là không có.

## Các bài gần nhất

| Bài | Chỉnh cái gì | Cách theo dõi nền | Cần nhãn bệnh nhân mới? | Khác ta ở đâu | Đã đọc |
|---|---|---|---|---|---|
| **Temko 2013** | **Xác suất đầu ra** của SVM | Trung bình các xác suất dưới ngưỡng trong khoảng 10 phút trước, rồi trừ đi | Không | Chỉ trừ mức nền, không chia độ phân tán; trẻ sơ sinh; một bộ phân loại | Toàn văn |
| **O'Shea 2018** | **Xác suất đầu ra** của CNN | Dùng lại bước của Temko 2013 | Không | Không đo riêng tác dụng của bước này trong các đoạn đã đọc | Phần phương pháp |
| **Daly 2023, Daly 2024** | **Xác suất đầu ra** của mạng sâu | So xác suất hiện tại với trung bình 10 phút trước, riêng từng bệnh nhân | Không | Có dùng dữ liệu Helsinki; không đo riêng bước này trong các đoạn đã đọc; làm trơn không nhân quả | Phần phương pháp |
| **Osorio 1998, Haas 2007** | Đặc trưng năng lượng tín hiệu | Trung vị 30 phút, quên theo hàm mũ với nửa đời 30 phút; lấy tỉ số trên nền | Bản chung: không | Không có bộ phân loại học máy; điện cực trong sọ | Toàn văn Haas 2007 |
| **Logesparan 2015** (MDM) | Đặc trưng "line length" | Trung vị có quên dần | Không | Chỉnh trước bộ phân loại | Công thức, qua Bogaarts 2016 |
| **Bogaarts 2016** (Novelty-MDM) | 103 đặc trưng trước SVM | MDM, loại đoạn bất thường khỏi nền | Cần chuyên gia chọn 3 phút nền ban đầu | Chỉnh đặc trưng | Gần hết toàn văn |
| **Raghu 2020** (AM-FBC) | Đặc trưng trước SVM | Hiệu chỉnh nền bằng trung vị thích nghi | Chưa rõ | Chỉnh đặc trưng; có thử CHB-MIT | Tóm tắt |
| **Hopfengärtner 2014** | Ngưỡng trên năng lượng 2,5–12 Hz | Ngưỡng thích nghi | Không nêu trong tóm tắt | Không có bộ phân loại học máy | Tóm tắt |
| **Mansouri 2019** | Ngưỡng trên năng lượng dải tần | Trung bình có trọng số của ba đoạn quá khứ | Không | Không có bộ phân loại học máy; CHB-MIT | Toàn văn, một phần qua tóm lược |
| **Temko 2017** | Trọng số mô hình GMM | SVM tự gán nhãn cho bé mới | Không | Cập nhật mô hình, không chỉnh điểm số | Một phần toàn văn |
| **Feng 2026** | Tham số mạng khi test | Hàm mất mát tự giám sát | Không | Cập nhật mạng bằng dữ liệu test | Tóm tắt |

Ngoài EEG, xác minh giọng nói đã chuẩn hóa điểm số để dùng chung một ngưỡng từ lâu (Auckenthaler 2000). Phát hiện bất thường trên luồng dữ liệu cũng làm tương tự với trung bình và độ lệch chuẩn trượt (Ahmad 2016, arXiv 1607.02480).

### Con số cần nhớ của Temko 2013
- Phát triển trên 38 trẻ (1.479 giờ), rồi kiểm tra một lần trên 51 trẻ khác (2.540 giờ).
- AUC trên tập kiểm tra: 93,4% → 96,1%. Báo sai: 0,42 → 0,24 lần/giờ khi giữ mức phát hiện 70% thời lượng cơn.
- Tác giả viết rằng bước này dùng được cho các bộ phát hiện khác có đầu ra xác suất. Phản biện biết bài này sẽ hỏi ta khác gì.

### Bài học từ Bogaarts 2016
MDM không tốt hơn nền cố định (p = 0,27), một phần vì các đoạn giống cơn lọt vào nền. Điều này ủng hộ việc ta cắt giá trị cực đoan khi cập nhật, nhưng ta chưa có thí nghiệm chứng minh bước cắt giúp ích.

## Rà thêm các bài 2021–2026

Cách tìm: Europe PMC với 8 nhóm từ khóa (ngưỡng thích nghi, chuẩn hóa điểm số, nền xác suất, EWMA, z-score trượt, ngưỡng riêng bệnh nhân, thích nghi khi test, báo sai theo giờ), 132 bài arXiv, Google Scholar (các bài từ 2021 trích Temko 2013) và tìm web. Tải được khoảng 126 toàn văn rồi quét bằng mẫu câu; chỉ đọc kỹ các đoạn khớp.

### Cùng hướng chỉnh theo bệnh nhân
| Bài | Họ làm gì | Liên quan tới ta |
|---|---|---|
| **Daly 2024** (Sci Rep) | Mạng sâu, chỉnh xác suất từng bệnh nhân theo trung bình 10 phút trước | Bằng chứng mới nhất rằng ý tưởng đang được dùng với mạng sâu |
| **Daly 2023** (EUSIPCO) | Cùng bước hậu xử lý, thêm nhãn giả | Như trên |
| **LookAroundNet 2026** (arXiv) | Dùng ngưỡng cố định 0,85; phần tổng quan mô tả Temko 2013 | Người trong ngành vẫn biết và trích Temko 2013 |
| **Yang 2021** (arXiv 2103.10900) | CNN-LSTM lọc trước; sau đó ngưỡng bằng phân vị 85 của hai giờ gần nhất trên chỉ số sóng tuần hoàn | Ngưỡng trượt không nhãn, nhưng trên đặc trưng tín hiệu |
| **E-norms 2026** (medRxiv, chỉ tóm tắt) | Ngưỡng riêng từng bệnh nhân từ bản ghi không có cơn; 10 bệnh nhân CHB-MIT | Cần biết trước bản ghi nào không có cơn; tóm tắt không nêu số báo sai mỗi giờ |
| **Shafiezadeh 2024** (Sensors) | Hiệu chỉnh mạng dự báo bằng ít nhất một cơn của bệnh nhân mới | Cần nhãn |
| **Bakhtiarvand 2026** (arXiv 2611.27783) | Z-score trên logit để phân loại loại cơn chưa biết | Mục đích khác, không theo thời gian |
| **Benchmark TUSZ 2026** (Sci Rep) | Nêu hiệu chỉnh bằng đoạn đầu không có cơn và ngưỡng từng bệnh nhân là việc tương lai | Cho thấy vấn đề còn được quan tâm |
| **CMEpiNet 2026** (Sensors) | Nêu ngưỡng từng bệnh nhân là việc tương lai | Như trên |

Ngược lại, Hogan 2025 (npj Digit Med) cố ý chỉ làm trơn và dùng ngưỡng 0,5, đồng thời thấy ngưỡng tốt nhất trên Helsinki lệch xuống 0,3–0,4 ở các mô hình lớn. Đây là bằng chứng rất hợp để dẫn cho vấn đề lệch thang điểm.

### Cùng hướng kiểm toán và benchmark
| Bài | Nội dung | Ảnh hưởng tới ta |
|---|---|---|
| **Johny 2026** (arXiv 2611.26929) | Tái lập một bài thích nghi mô hình nền trên CHB-MIT; mức tăng 36,2 và 29,5 điểm gần như biến mất. Kiểm một cách chia dùng chung ở ít nhất 14 bài, trong đó chb21 ở tập kiểm định và chb01 ở tập huấn luyện là cùng một người | **Gần nhất với phần kiểm toán của ta; bắt buộc trích** |
| **Dan 2026** (SzCORE, ICML) | 28 thuật toán, 65 người, 4.360 giờ giữ kín; F1 cao nhất 32% | Cho thấy kết quả tự báo cáo không giữ được trên người mới |
| **Tegenaw 2026** (BioData Mining) | Tổng quan 48 bài sơ sinh; 16,7% số bài có nguy cơ rò rỉ cao | Dẫn cho phần động cơ |
| **Shafiezadeh 2024** (J Neural Eng) | Chỉ 21 bài, khoảng 4% số bài dự báo cơn, kiểm tra trên bệnh nhân độc lập | Dẫn cho phần động cơ |

Phần kiểm toán của ta khác ở đối tượng (DTDGC-SSFFN), chấm theo cơn, và chạy cả PS lẫn CP. Không được viết rằng ta là bên đầu tiên kiểm toán CHB-MIT.

### Chưa xác minh được
- Gopalakrishnan 2026 (TechRxiv) có "dynamic threshold selection" cho EEG đeo; trang chặn bot nên chưa biết cách chọn ngưỡng.
- E-norms 2026: chưa đọc toàn văn vì medRxiv cũng chặn bot.

## Ta còn gì để nhận

**Có thể nhận, cần viết hẹp:**
1. Đo tác dụng của chuẩn hóa điểm số trên 5 kiến trúc học sâu, 3 seed, 174 cơn, ở cùng mục tiêu báo động, cho cả PS lẫn CP.
2. Biến thể W-EWMA: chuẩn hóa cả vị trí và độ phân tán trên logit, cắt ở 3 độ lệch chuẩn khi cập nhật, bộ nhớ O(1), đặt lại sau mỗi đoạn ghi.
3. Bằng chứng rằng chỉnh thang điểm giúp nhiều hơn đổi kiến trúc trong thí nghiệm này: ở PS, trung bình +17,7 điểm so với +0,3 điểm khi đổi DTDGC sang DTDGC-Lite.

**Không được viết:**
- "We propose a novel score normalization", "the first to normalize classifier outputs".
- Rằng chưa ai xử lý lệch nền giữa các bệnh nhân mà không cần nhãn.

## Thí nghiệm còn thiếu

Cần thêm hai baseline, đều chạy trên logit đã lưu, không cần GPU:
1. **Temko 2013:** trừ trung bình các xác suất dưới ngưỡng trong 10 phút trước.
2. **MDM trên logit:** trung vị có quên dần, K = 236 giây, λ = 0,99 (giá trị tối ưu của Logesparan, theo Bogaarts 2016).

- Nếu W-EWMA hơn cả hai: có thể nhận biến thể này là đóng góp về phương pháp.
- Nếu ngang nhau: bỏ tuyên bố về phương pháp mới, giữ đóng góp là đánh giá có hệ thống.

Nên ghi trước quy tắc so sánh rồi mới chạy: cùng quy trình chọn ngưỡng, cùng 1 và 2 FA/h, giữ tham số gốc của từng bài.

## Câu cho phần Related Work

> Adapting seizure detectors to a patient's recent background is well established. Osorio et al. normalized a spectral foreground by an exponentially forgetting background median, and later work applied median-decaying-memory normalization to classifier inputs. Closest to our approach, Temko et al. subtracted an adaptively estimated background level from SVM seizure probabilities in neonates, and the same step has since been reused with deep networks (O'Shea et al., 2018; Daly et al., 2023, 2024). We do not claim the principle as new. We instead quantify how causal, label-free normalization of both location and scale affects five deep architectures at matched false-alarm targets in patient-specific and cross-patient settings.

## Mục BibTeX đã đối chiếu với Crossref hoặc arXiv

```bibtex
@article{temko2013background,
  author  = {Temko, Andriy and Boylan, Geraldine and Marnane, William and Lightbody, Gordon},
  title   = {Robust Neonatal {EEG} Seizure Detection Through Adaptive Background Modeling},
  journal = {International Journal of Neural Systems},
  volume  = {23}, number = {4}, pages = {1350018}, year = {2013},
  doi     = {10.1142/S0129065713500184}
}
@inproceedings{oshea2018depth,
  author    = {O'Shea, Alison and Lightbody, Gordon and Boylan, Geraldine and Temko, Andriy},
  title     = {Investigating the Impact of {CNN} Depth on Neonatal Seizure Detection Performance},
  booktitle = {40th Annual International Conference of the IEEE Engineering in Medicine and Biology Society (EMBC)},
  pages     = {5862--5865}, year = {2018},
  doi       = {10.1109/EMBC.2018.8513617}
}
@article{daly2024analysis,
  author  = {Daly, Aengus and Lightbody, Gordon and Temko, Andriy},
  title   = {Analysis of the Impact of Deep Learning Know-How and Data in Modelling Neonatal {EEG}},
  journal = {Scientific Reports},
  volume  = {14}, number = {1}, pages = {28059}, year = {2024},
  doi     = {10.1038/s41598-024-78979-y}
}
@inproceedings{daly2023bridging,
  author    = {Daly, Aengus and Lightbody, Gordon and Temko, Andriy},
  title     = {Bridging the Source-Target Mismatch with Pseudo Labeling for Neonatal Seizure Detection},
  booktitle = {31st European Signal Processing Conference (EUSIPCO)},
  pages     = {1100--1104}, year = {2023},
  doi       = {10.23919/EUSIPCO58844.2023.10290015}
}
@article{tegenaw2026leakage,
  author  = {Tegenaw, Geletaw Sahle and Song, Hailin and Ward, Tomas},
  title   = {Generalization or Mirage? Data Leakage and Reported Performance in Neonatal {EEG} Seizure Detection Models: A Systematic Review},
  journal = {BioData Mining},
  volume  = {19}, number = {1}, pages = {52}, year = {2026},
  doi     = {10.1186/s13040-025-00516-y}
}
@misc{johny2026chbmit,
  author = {Johny, Joseph Sankoorikal and Sankoorikal, Antony J.},
  title  = {Large Reported {CHB-MIT} Adaptation Gains Disappear with Pretrained Encoders and Matched Probes},
  year   = {2026}, eprint = {2611.26929}, archivePrefix = {arXiv}
}
@article{osorio1998realtime,
  author  = {Osorio, Ivan and Frei, Mark G. and Wilkinson, Steven B.},
  title   = {Real-Time Automated Detection and Quantitative Analysis of Seizures and Short-Term Prediction of Clinical Onset},
  journal = {Epilepsia},
  volume  = {39}, number = {6}, pages = {615--627}, year = {1998},
  doi     = {10.1111/j.1528-1157.1998.tb01430.x}
}
@article{haas2007strategies,
  author  = {Haas, Shane M. and Frei, Mark G. and Osorio, Ivan},
  title   = {Strategies for Adapting Automated Seizure Detection Algorithms},
  journal = {Medical Engineering \& Physics},
  volume  = {29}, number = {8}, pages = {895--909}, year = {2007},
  doi     = {10.1016/j.medengphy.2006.10.003}
}
@article{logesparan2015normalization,
  author  = {Logesparan, Lojini and Rodriguez-Villegas, Esther and Casson, Alexander J.},
  title   = {The Impact of Signal Normalization on Seizure Detection Using Line Length Features},
  journal = {Medical \& Biological Engineering \& Computing},
  volume  = {53}, pages = {929--942}, year = {2015},
  doi     = {10.1007/s11517-015-1303-x}
}
@article{bogaarts2016novelty,
  author  = {Bogaarts, J. G. and Hilkman, D. M. W. and Gommer, E. D. and van Kranen-Mastenbroek, V. H. J. M. and Reulen, J. P. H.},
  title   = {Improved Epileptic Seizure Detection Combining Dynamic Feature Normalization with {EEG} Novelty Detection},
  journal = {Medical \& Biological Engineering \& Computing},
  volume  = {54}, number = {12}, pages = {1883--1892}, year = {2016},
  doi     = {10.1007/s11517-016-1479-8}
}
@article{raghu2020crossdatabase,
  author  = {Raghu, S. and Sriraam, Natarajan and Gommer, Erik D. and Hilkman, Danny M. W. and Temel, Yasin and Rao, Shyam Vasudeva and Hegde, Alangar Satyaranjandas and Kubben, Pieter L.},
  title   = {Cross-Database Evaluation of {EEG} Based Epileptic Seizures Detection Driven by Adaptive Median Feature Baseline Correction},
  journal = {Clinical Neurophysiology},
  volume  = {131}, number = {7}, pages = {1567--1578}, year = {2020},
  doi     = {10.1016/j.clinph.2020.03.033}
}
@article{hopfengartner2014adaptive,
  author  = {Hopfeng{\"a}rtner, R{\"u}diger and Kasper, Burkhard S. and Graf, Wolfgang and Gollwitzer, Stephanie and Kreiselmeyer, Gernot and Stefan, Hermann and Hamer, Hajo},
  title   = {Automatic Seizure Detection in Long-Term Scalp {EEG} Using an Adaptive Thresholding Technique: A Validation Study for Clinical Routine},
  journal = {Clinical Neurophysiology},
  volume  = {125}, number = {7}, pages = {1346--1352}, year = {2014},
  doi     = {10.1016/j.clinph.2013.12.104}
}
@article{mansouri2019online,
  author  = {Mansouri, Amirsalar and Singh, Sanjay P. and Sayood, Khalid},
  title   = {Online {EEG} Seizure Detection and Localization},
  journal = {Algorithms},
  volume  = {12}, number = {9}, pages = {176}, year = {2019},
  doi     = {10.3390/a12090176}
}
@article{temko2017personalized,
  author  = {Temko, Andriy and Sarkar, Achintya Kr. and Boylan, Geraldine B. and Mathieson, Sean and Marnane, William P. and Lightbody, Gordon},
  title   = {Toward a Personalized Real-Time Diagnosis in Neonatal Seizure Detection},
  journal = {IEEE Journal of Translational Engineering in Health and Medicine},
  volume  = {5}, pages = {1--14}, year = {2017},
  doi     = {10.1109/JTEHM.2017.2737992}
}
@article{feng2026tta,
  author  = {Feng, Hailing and Zhao, Yanna and Nie, Chenxi and Wang, Han and Li, Yijia and Lian, Jilong},
  title   = {Enhancing Cross-Patient Seizure Detection with Test-Time Adaptation},
  journal = {International Journal of Neural Systems},
  volume  = {36}, number = {11}, pages = {2650042}, year = {2026},
  doi     = {10.1142/S0129065726500425}
}
@article{auckenthaler2000score,
  author  = {Auckenthaler, Roland and Carey, Michael and Lloyd-Thomas, Harvey},
  title   = {Score Normalization for Text-Independent Speaker Verification Systems},
  journal = {Digital Signal Processing},
  volume  = {10}, number = {1--3}, pages = {42--54}, year = {2000},
  doi     = {10.1006/dspr.1999.0360}
}
```

## Giới hạn của lần rà này
- Chưa đọc toàn văn Osorio 1998, Logesparan 2015, Raghu 2020, Hopfengärtner 2014 và Feng 2026.
- Chưa tìm riêng trong IEEE Xplore, Scopus và Web of Science. Bằng sáng chế và phần mềm thương mại (Persyst, encevis) chỉ xem lướt.
- Đợt 2021–2026 quét toàn văn bằng mẫu câu, nên bài dùng từ khác thường vẫn có thể sót; năm bài trên PMC chỉ có tóm tắt.
- Nhiều hệ thống có thể chỉnh nền trong phần hậu xử lý mà không nhắc trong tóm tắt, như O'Shea 2018. Kiểu đó rất dễ sót.
