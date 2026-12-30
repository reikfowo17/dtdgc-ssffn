"""Select by development scores only. Refit on all eight and score four new patients."""

from pathlib import Path
import csv
import numpy as np
import torch
from screen import MODES, train, features, paths, select, metrics
from extra_features import extra_paths, PATIENTS


def read_table(filename, patients, modes=None):
    with open(filename, newline="") as f:
        rows = list(csv.DictReader(f))
    if modes is None:
        modes = list(dict.fromkeys(r["mode"] for r in rows))
    scores = {
        (r["mode"], int(r["seed"]), int(r["patient"])): (
            float(r["auc"]),
            float(r["ap"]),
        )
        for r in rows
    }
    assert len(scores) == len(rows) == len(modes) * 3 * len(patients)
    return {
        m: np.array([[scores[m, s, i] for i in patients] for s in (7, 11, 19)])
        for m in modes
    }


def winners(dev):
    candidates = [m for m in dev if m != "baseline"]
    return list(
        dict.fromkeys(
            ["baseline"]
            + [max(candidates, key=lambda m: dev[m][:, :, i].mean()) for i in (0, 1)]
        )
    )


if __name__ == "__main__":
    torch.set_num_threads(1)
    modes = winners(read_table("results/screen.csv", range(1, 9), MODES))
    print("Selected", modes, flush=True)
    data = list(map(features, paths()))
    test = list(map(features, extra_paths()))
    Path("results").mkdir(exist_ok=True)
    with open("results/holdout.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["mode", "seed", "patient", "auc", "ap"])
        for mode in modes:
            records = [select(r, mode) for r in data]
            for seed in (7, 11, 19):
                net = train(records, mode, seed)
                with torch.no_grad():
                    for patient, r in zip(PATIENTS, test, strict=True):
                        *xs, y = select(r, mode)
                        out.writerow(
                            [mode, seed, patient, *metrics(net(*xs).numpy(), y)]
                        )
                f.flush()
