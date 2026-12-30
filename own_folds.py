"""Repeat the mixed-cohort comparison with all 24 development patients out of fold."""

import csv

from baseline_report import metrics
from baseline_study import CASES, D, paths
from own_study import ROOT, SEEDS, prepare, score, train


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    cohorts = {
        "chb": paths(),
        **{
            key: [D / (name + ".edf") for name in names] for key, names in CASES.items()
        },
    }
    ps = [p for group in cohorts.values() for p in group]
    records = [prepare(p) for p in ps]
    with (ROOT / "replication.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["model", "cohort", "patient", "fold", "seed", "auc", "ap", "bce"]
        )
        for fold in range(4):
            fit = [r for j, r in enumerate(records) if j % 4 != fold]
            test = list(range(fold, len(records), 4))
            for seed in SEEDS:
                for name in ("tri", "slower", "change", "dual", "onset", "shared"):
                    mode = "tri" if name == "slower" else name
                    lr = 0.001 if name == "slower" else 0.002
                    net = next(train(fit, mode, seed, [80], lr))[1]
                    for j in test:
                        y = records[j][-1].numpy()
                        z = score(net, mode, records[j]).mean(1)
                        writer.writerow(
                            [
                                name,
                                list(cohorts)[j // 8],
                                ps[j].stem,
                                fold,
                                seed,
                                *metrics(z, y),
                            ]
                        )
                print(fold, seed, flush=True)
                f.flush()


if __name__ == "__main__":
    main()
