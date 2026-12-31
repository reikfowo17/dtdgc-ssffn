# B4 with a second detector for unusual EEG changes

**The combined detector reached the target on this pilot.** It caught CHB14 and the first CHB20 seizure in addition to the original B4 detections. It missed CHB13 and CHB16. The first active second inside a seizure counts as detection. CHB14 had just one active second and was missed when excluded from model selection.

| Detector | Seizures caught | Sensitivity | FA/h | Median delay |
|---|---:|---:|---:|---:|
| Original B4, three seeds averaged | 14/18 | 77.8% | 1.03 | 13.5 s |
| New ensemble alone | 14/18 | 77.8% | 0.26 | 17 s |
| Anomaly detector alone | 13/18 | 72.2% | 0.43 | 12 s |
| Combined | 16/18 | 88.9% | 0.60 | 11.5 s |
| Reselect with each patient excluded | 15/18 | 83.3% | 0.60 | 11 s |

We averaged four variants trained with full CHB training recordings, including channel pooling, augmentation and hard-negative mining. We normalized that score and a separate measure of unusual band power against past EEG. The stronger signal feeds a trailing 10-second mean with three confirmations. CHB07/08 calibration at 0.75 FA/h gave a tail threshold of 0.04. The two standalone components above use that same threshold.

**How reliable is it?** We screened 1,944 settings on 12 seizures from 12 patients. Some settings gave identical thresholds. We used these patients to design the search, so even the patient exclusion check is exploratory. The winner caught 10/12 at 0.40 FA/h. On six additional seizures from four returning patients it caught 6/6 at **1.21 FA/h**. CHB23 accounted for eight of 14 false alarms overall.

Across 23.40 non-seizure hours the rate was 0.60 FA/h with the usual 30-second scoring margin and 0.64 without it. The 95% patient bootstrap intervals were wide (69–100% sensitivity, 0.18–1.01 FA/h). Only four detections came within ten seconds. Keep the configuration fixed for new patients and longer seizure-free recordings.

## Reproduce

After the [onset study](b4-onset.md), run these scripts from the repository root.

```
python competitive_train.py
python competitive_temporal.py
python competitive_report.py
python competitive_verify.py
python competitive_detector.py
python competitive_detector.py --verify
```

The [output folder](../../results/own/background/continuous/competitive/) holds the CSVs and `detector.pt` locally. Use `competitive_detector.detect(power, background, weights)` on a single recording with the arrays from `extract(x, power_only=True)`.
