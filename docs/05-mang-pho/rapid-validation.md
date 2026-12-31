# Does faster B4 generalize?

**The faster detector improved on previous B4 but missed all three targets on new patients.** Keep it as a research baseline. The [94.4% pilot result](rapid.md) came from recordings used to choose settings.

| Frozen detector | Seizures caught | Sensitivity | FA/h | Median delay |
|---|---:|---:|---:|---:|
| Previous B4 | 9/13 | 69.2% | 0.85 | 13 s |
| Faster B4 | 10/13 | 76.9% | 0.80 | 11 s |

Faster B4 was earlier on all nine shared detections. Only three of 13 seizures triggered in under 10 seconds. The median includes detected seizures only.

| Patient | Faster B4 hits | FA/h | Median delay |
|---|---:|---:|---:|
| CHB09 | 3/3 | 0.64 | 8 s |
| CHB12 | 3/6 | 1.52 | 26 s |
| CHB24 | 4/4 | 0.51 | 11 s |

All three misses were in CHB12_08. One alarm started exactly at seizure end, too late to count. There were 16 false alarms over 20.09 non-seizure hours, or 17 without the usual 30-second scoring margin. The four seizure-free files alone had seven false alarms in 8.23 hours (0.85/h).

## Protocol

We froze the checkpoint and thresholds before testing. We took the first two seizure files and first two explicitly seizure-free files in summary order per patient. CHB24 listed only seizure files. All three patients were outside this detector’s training, calibration and selection data. They belong to the same CHB-MIT dataset, and CHB09 supplied 71% of non-seizure hours.

Run `python fetch_validation.py` then `python rapid_validation.py --refresh` with the original local checkpoint. Results are under `results/own/background/continuous/competitive/validation/`. Keep these results separate from future tuning. Use new recordings for the next confirmation.
