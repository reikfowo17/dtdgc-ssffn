# B4 alarm latency

**Keep the original alarm and test a second path for strong signals.** The original uses a trailing 10-second mean and three consecutive qualifying seconds. The extra path uses five seconds and two confirmations, at half the calibrated tail threshold. Either path can trigger. No future samples or model retraining are needed to change the rule.

## Results at the 1 FA/h calibration target

Each row uses the same 18 seizures from 12 patients across three seeds. Counts include repeated evaluations. Delay is the first qualifying second during a seizure, with onset indexed as zero. Misses are excluded from the median.

| Rule | Detected / 54 | Median delay | By +10 s | Actual FA/h |
|---|---:|---:|---:|---:|
| Original | 39 | 17 s | 11 | 1.15 |
| Single confirmation | 39 | 18 s | 16 | 1.24 |
| Five seconds, two confirmations only | 38 | 15 s | 14 | 1.24 |
| Original plus five-second path | 40 | 16 s | 13 | 1.22 |

The extra path was faster on 12 of 39 matched detections, unchanged on 27 and slower on none. Median paired savings were zero. The one-second difference in overall medians does not imply every detection got faster.

- On the [original recordings](background-continuous.md), the extra path kept 23/36 detections. Median delay stayed at 15 s and FA/h rose from 0.97 to 1.06.
- On six additional seizures from the same CHB19/20/22/23 patients, detections rose from 16/18 to 17/18, median delay fell from 20.5 to 19 s and FA/h stayed at 1.73.
- Averaging three B4 logits with the original alarm caught all six additional seizures at 16 s median delay, with 2.07 FA/h.

This is exploratory. Keep the existing default if false alarms are the priority. Each rule and seed used CHB07/08 for calibration. The follow-up used different recordings from previously studied patients.

## Reproduce

With Phase 2 outputs, run `python b4_followup.py --fetch`, then `python b4_followup.py`. Run `python b4_latency.py` with and without `--followup`. Add `--ensemble` for averaged logits. See `results/own/background/continuous/latency*.csv` for all nine rules at 0.5, 1 and 2 FA/h targets.
