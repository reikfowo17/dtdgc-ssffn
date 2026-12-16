# CHB-MIT and Helsinki binary benchmark runbook

The independent baseline evaluates robustness, continuous-EEG false alarms, detection of later seizures, cross-patient generalization (CP), and adaptation with 60, 180, or 300 labeled seconds of target EEG (FT). The patient-specific model is PS. CHB-MIT and Helsinki have separate source cohorts and outputs; see `src/clean_benchmark.py` for the executable protocol.

## What counts as held-out EEG

- CHB-MIT: the remainder of the first seizure file after the training seizure and subsequent EDFs in manifest order. `chb01` and `chb21` are one person and are both excluded as CP sources for either target. EDFs before the first seizure file are outside this test interval; for `chb24`, files listed by PhysioNet without seizure intervals are treated as background under the official seizure index, subject to the annotation caveat in [the reproduction notes](full-paper-reproduction.md).
- Helsinki: consensus requires three valid ratings and at least two positive votes. Unlabeled seconds are excluded. When there is a seizure-bearing training prefix with background and at least one later seizure, all models use the same chronological holdout. Otherwise the whole labeled recording is eligible for CP evaluation only, including recordings without seizures. Later-seizure detection here is a chronological holdout, not a leave-one-seizure-out experiment.
- FT budgets use distinct one-second clips from the training prefix. The selection aims for a 50:50 class split, fills with the available other class when necessary, and is nested across budgets. A case with too little prefix EEG is omitted from that budget's paired comparison. This is a labeled-clip budget, not a claim that a short contiguous recording always suffices to collect both classes.
- Alarm smoothing and merging reset across EDF boundaries and gaps in valid labels. The denominator for FA/h is labeled non-seizure time in the test intervals. For comparisons with PS or FT, use the corresponding paired cohort and check `case_ids` for both models before comparing.

## Verified pilots

| Dataset | Evidence | Outcome |
| --- | --- | --- |
| CHB-MIT | `results/full_benchmark/local_chb_pilot` | Local CUDA smoke run saved three JSON/NPZ pairs and a summary. Both `chb01` and `chb21` used only `chb02` as CP source and produced all three FT budgets. `chb02` produced FT60 and FT180; its 212-second prefix cannot supply FT300. |
| Helsinki | [Kaggle pilot v2](https://www.kaggle.com/code/adonis122/dtdgc-full-helsinki-pilot), `results/full_benchmark/kaggle_helsinki_pilot_v2/results` | `coverage.json` lists both expected cases with no failures. Both `eeg13` and `eeg66` produced CP, PS, and all three FT budgets. Saved finite probability arrays align with 64 labeled test seconds per case. |

Pilots use reduced training and a truncated test interval; their scores do not estimate benchmark performance. The manifest audit found 24 CHB-MIT case IDs (23 people) and 79 Helsinki recordings. Header checks found all required montage channels on the 474 CHB-MIT evaluation EDFs and all 79 Helsinki EDFs. The Helsinki label inventory has 33 recordings without a consensus seizure and 39 recordings eligible for a chronological PS split before applying the FT budget checks.

## Full runs and collection

The verified staged directories under `results/full_benchmark/stage` cover 24 CHB-MIT folds in four shards and 79 Helsinki folds in ten shards, each exactly once. Each shard prepares the entire source cohort. A shard's `coverage.json` must be checked against the per-case JSON/NPZ pairs; Kaggle's `COMPLETE` status alone does not establish that every fold passed.

At the last check, [CHB-MIT shard 1/4](https://www.kaggle.com/code/adonis122/dtdgc-full-chb-1of4) was queued. The first full Helsinki submission was rejected with `Maximum batch GPU session count of 2 reached`; the staged Helsinki shards are ready to submit when a slot opens.

Once a GPU session slot is available, submit the next staged directory with the configured Kaggle account. For example, from the repository root:

```powershell
kaggle kernels push -p results/full_benchmark/stage/dtdgc-full-helsinki-1of10 --accelerator NvidiaTeslaT4 --timeout 43200
kaggle kernels status adonis122/dtdgc-full-helsinki-1of10
```

Collect outputs into a distinct directory per shard, using `--page-size 200` for the output listing. When all shards are downloaded, check expected IDs, empty failure lists, non-smoke configuration, finite probability arrays, and identical held-out labels across models inside each fold. Combine the case JSON/NPZ pairs into one directory per dataset, then run `python -m src.clean_benchmark summary --dataset <chb|helsinki> --cache <cache-dir> --out <combined-dir>`. Do not include pilot files in those directories.
