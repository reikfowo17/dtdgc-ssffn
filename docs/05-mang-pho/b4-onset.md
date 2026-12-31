# Does weighting seizure onset speed up B4?

**Keep standard B4 training.** At the 1 FA/h target, none of the three weighting schemes reduced the median delay on seizures detected by both models. Each lost two or three detections and added none.

| Loss with original alarm | During seizure | By +10 s | Median delay | Actual FA/h |
|---|---:|---:|---:|---:|
| Standard B4 | 39/54 | 11 | 17 s | 1.15 |
| First 5 s ×2 | 36/54 | 11 | 15.5 s | 1.10 |
| First 10 s ×2 | 37/54 | 11 | 18 s | 1.01 |
| First 10 s ×4 | 36/54 | 12 | 14.5 s | 0.95 |

The last row looks fastest, but it dropped detections at +17, +39 and +67 seconds. Of 36 matched detections, nine were faster, 14 slower and 13 unchanged. With the [dual-path alarm](b4-latency.md), standard training caught 40/54 versus 36–37/54 for weighted training.

These are 18 seizures from 12 patients, each evaluated with three seeds. We reused the latency study recordings and calibrated each fit on CHB07/08. The alarm rule stayed fixed within each comparison. Delay uses the first active second during the seizure.

Only 15–28 of 1,280 sampled seconds per run fell within ten seconds of an observed onset. We kept the same batches, normalized total positive weight over the training set and required a preceding negative sample. An excerpt starting during a seizure received no onset bonus for that event.

After the latency study, run `python b4_onset.py` and `python b4_onset_report.py`. Per-file predictions, events and summaries for all three alarm budgets are under `results/own/background/continuous/onset/`.
