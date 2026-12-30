"""Within-cohort four-fold replication of the SpectralNet sampling pilot."""

import csv
from pathlib import Path

from baseline_report import metrics
from baseline_study import CASES, D, fit, paths, prepare


def main(pooled=False):
    root = Path("results/replication")
    root.mkdir(parents=True, exist_ok=True)
    cohorts = {
        "chb": paths(),
        **{k: [D / (p + ".edf") for p in names] for k, names in CASES.items()},
    }
    groups = (
        {"pooled": [p for files in cohorts.values() for p in files]}
        if pooled
        else cohorts
    )
    with (root / ("pooled.csv" if pooled else "spectral.csv")).open(
        "w", newline=""
    ) as out:
        writer = csv.writer(out)
        writer.writerow(
            ["dataset", "patient", "fold", "seed", "mode", "auc", "ap", "bce"]
        )
        for name, files in groups.items():
            records = [prepare(p) for p in files]
            for fold in range(4):
                test = list(range(fold, len(files), 4))
                train = [i for i in range(len(files)) if i not in test]
                xs = [[records[i][0] for i in train + test]]
                ys = [records[i][-1] for i in train]
                for seed in (7, 11, 23):
                    for mode in ("random", "balanced"):
                        scores = next(
                            fit("spectral", xs, ys, 0.002, [80], mode, seed, 16)
                        )[2]
                        for j, i in enumerate(test, len(train)):
                            cohort = list(cohorts)[i // 8] if pooled else name
                            writer.writerow(
                                [
                                    cohort,
                                    files[i].stem,
                                    fold,
                                    seed,
                                    mode,
                                    *metrics(scores[j], records[i][-1].numpy()),
                                ]
                            )
                out.flush()
                print(name, fold, flush=True)


if __name__ == "__main__":
    import sys

    main("--pooled" in sys.argv)
