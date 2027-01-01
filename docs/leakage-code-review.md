# EEG leakage review at e7ebdc4

## Held-out annotations influence legacy training

[`plan_case`](../src/original/reproduction/author_run.py#L22) labels the entire timeline before it partitions files. [`label_file`](../src/original/reproduction/author_protocol.py#L35) looks up the next seizure episode up to one hour ahead, including across an EDF boundary. A seizure in a test EDF can therefore classify the end of the preceding training EDF as preictal. [`draw_training`](../src/original/reproduction/author_protocol.py#L106) samples by category. The binary task combines those categories **after** sampling, so it inherits the dependence. [Window bundles](../src/benchmark/window_benchmark.py#L32) use the same routine.

With seed 7 and the local summary timelines, I held the file partition and training episode fixed, erased test annotations and repeated the draw. The second column counts original draws whose category changed. The last column counts original sample coordinates lost on resampling, including multiplicities. That count also reflects changes in random draws downstream.

| Case | Changed category | Removed draws |
|---|---:|---:|
| CHB07 | 90 | 679 |
| CHB17 | 400 | 1,151 |
| CHB20 | 800 | 1,074 |
| CHB21 | 400 | 655 |
| CHB23 | 117 | 662 |

Build training labels from the training timeline alone. For preictal prediction, censor any training window whose forecast horizon extends beyond observed training data without a known event. Rebuild bundles and verify that changes to held-out annotations leave training draws unchanged.

## CHB24 chronology reverses in the paper runner

[`paper_run.py`](../src/original/reproduction/paper_run.py#L240) appends EDFs omitted from the summary. [`parse_timeline`](../src/original/reproduction/paper_protocol.py#L49) assigns each untimed entry a later synthetic date. With all 22 local CHB24 files and EDF header durations, training uses CHB24_11. The test set contains 3,600 seconds each from CHB24_02, _05, _08 and _10. All four precede _11 in RECORDS. This violates forward evaluation even though the windows are disjoint. The earlier summary-only check could not see the appended files.

Merge annotations into the canonical recording order before splitting. Reject ambiguous order and check test coordinates against the last training coordinate in that independent ordering.

## Legacy cross-patient calibration has an indirect dependency

[`clean_benchmark.fold`](../src/benchmark/clean_benchmark.py#L288) trains B's cross-patient model on other subjects, including A. [`fa_calibration.calibrate`](../src/benchmark/fa_calibration.py#L187) can then use B's predictions to choose A's threshold. A's training prefix can influence A's operating point. For Helsinki cases without a usable cut, [the evaluation can start at zero](../src/benchmark/clean_benchmark.py#L157) while [source sampling](../src/benchmark/clean_benchmark.py#L221) can use part or all of that same file. This creates a possible path for actual evaluation samples. I did not measure its effect on saved results.

For strict subject isolation, regenerate each calibration prediction excluding both subjects. This concern applies to tuned CP and derived fine-tuned models. The fixed default threshold and independently trained PS models avoid this path.

## SAGE-EEG evidence

I checked the personal recording order and source lists against RECORDS and RECORDS-WITH-SEIZURES, covering 474 files and 23 subjects. All 15 nested rosters separated training and predicted subjects, including the CHB01/CHB21 alias. All 2,370 prediction arrays matched the 15 [published refit digests](05-mang-pho/low-fa/refits.json) when hashed in roster order. The code hashes matched the saved nested design. I did not refit the models.

[`nested_b4.py`](../nested_b4.py#L257) uses double exclusions for inner predictions. [SAGE-EEG-LF calibration](../low_fa.py#L109) consumes those predictions. The patient's labeled first event is intentional personalization. The SAGE-EEG-LF study reused a cohort whose earlier results were known, so it remains retrospective. None of the legacy findings establishes contamination of the SAGE-EEG estimates.

I compared the first 1,024 bytes of each aligned one-second EDF data record against all personal training prefixes. Of 2,557 exact matches, 2,554 contained only zeros in those bytes. The remaining three were mostly zeros and differed at 417 to 2,558 sample positions when compared across the first 18 stored channels. I found no convincing evidence of duplicated active EEG in this screen. It cannot exclude shifted, reordered or transformed duplicates, or assess the remaining channels of every flat match.

## Reproduce the two observed failures

Run `./.venv/Scripts/python.exe audit_legacy_splits.py` from the repository root with the local summaries, CHB24 EDFs and personal RECORDS index. The [probe](../audit_legacy_splits.py) reads local data and prints diagnostics. It does not modify training code or saved results.
