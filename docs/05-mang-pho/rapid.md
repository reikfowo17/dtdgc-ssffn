# Faster B4 alarms

**Follow-up.** The [frozen validation on three unseen patients](rapid-validation.md) found lower sensitivity and more false alarms than this pilot.

**The selected setting caught 17 of 18 seizures with a 9-second median delay and 13 false alarms over 23.40 non-seizure hours.** Ten seizures triggered in under 10 seconds. CHB15 took 39 seconds and CHB16 was missed.

| Detector | Sensitivity | Actual FA/h | Median delay |
|---|---:|---:|---:|
| Original Tri, 80 updates | 66.7% | 0.68 | 9.5 s |
| [Previous B4 ensemble](competitive.md) | 88.9% | 0.60 | 11.5 s |
| Faster B4 | 94.4% | 0.56 | 9 s |
| Reselect settings excluding each patient | 88.9% | 0.68 | 11.5 s |

On Tri’s 12 detections, faster B4 was earlier six times, later five times and tied once. On the previous B4’s 16 detections, it was earlier 12 times and later once. Delay starts at labeled onset and ends at the first active alarm during the seizure. Removing the 30-second false-alarm margin gave 14 false alarms (0.598/h).

## What changed

Average three seeds each of the hard-negative and channel-pooling models. Compare the normalized score with the anomaly score minus 0.5. Smooth the stronger signal’s tail over seven seconds and require three consecutive values at or below 0.04. A second check looks for sustained relative power in one band over 16 seconds. At a cutoff of 5.5 it recovered CHB13 at +20 seconds without adding a false alarm.

## How much to trust it

We inspected the missed events and chose settings using these same 12 patients. The main threshold came from CHB07/08. The 1,662-setting screen used the first recordings, whose winner reached a 10-second median overall. We chose the faster setting after looking at pooled results. The six seizures in repeat recordings were all detected, with 1.04 FA/h. Keep this configuration fixed for independent validation.

After the previous study, run `python rapid_study.py` for the search, `python rapid_report.py` for the selected results and `python rapid_detector.py` to verify the saved weights. The `rapid_*.csv` files are under `results/own/background/continuous/competitive/`. Use `rapid_detector.detect` with the existing `detector.pt`.
