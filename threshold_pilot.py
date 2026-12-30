"""Exploratory calibration sensitivity check on saved spectral scores."""

import csv
from pathlib import Path

import numpy as np

from src.benchmark.fa_calibration import Case

ROOT = Path("results/continuous")


def main(model="spectral"):
    spectral = model == "spectral"
    filename = "thresholds.csv" if spectral else f"{model}_thresholds.csv"
    with (ROOT / filename).open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "mode",
                "seed",
                "budget",
                "patient",
                "tail",
                "detected",
                "false_alarms",
                "hours",
                "alarm_s",
                "latencies",
            ]
        )
        for mode in ("window", "balanced" if spectral else "running"):
            for seed in (7, 11, 23) if spectral else (7,):

                def stream(i, mode=mode, seed=seed):
                    (p,) = ROOT.glob(f"chb{i:02}_*_{model}_{mode}_{seed}_probs.npz")
                    c = Case(p)
                    return c, c.score_stream("CP", 10, 3)

                val = [stream(i) for i in (7, 8)]
                options = []
                for tail in np.arange(0, 0.401, 0.005):
                    rows = [c.evaluate(s, tail) for c, s in val]
                    fa = sum(r["false_alarms"] for r in rows) / sum(
                        r["hours"] for r in rows
                    )
                    sens = np.mean([r["detected"] / r["seizures"] for r in rows])
                    duration = sum(b - a for c, _ in val for a, b in c.bounds)
                    warning = sum(r["alarm_s"] for r in rows) / duration
                    if warning <= 0.05:
                        options.append((sens, tail, fa))
                for budget in (0.5, 1, 2):
                    _, tail, _ = max(q for q in options if q[2] <= budget)
                    for i in (10, 11, 13, 14):
                        c, s = stream(i)
                        r = c.evaluate(s, tail, latencies=True)
                        writer.writerow(
                            [
                                mode,
                                seed,
                                budget,
                                i,
                                tail,
                                r["detected"],
                                r["false_alarms"],
                                r["hours"],
                                r["alarm_s"],
                                r["latencies_s"],
                            ]
                        )


if __name__ == "__main__":
    import sys

    for model in sys.argv[1:] or ["spectral"]:
        main(model)
