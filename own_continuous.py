"""Apply fixed Tri variants to six complete seizure-containing CHB recordings."""

import csv
from pathlib import Path

import numpy as np
import torch

from continuous_pilot import BUDGETS
from fusion_pilot import excerpt
from own_study import ROOT, SEEDS, model_for, score
from src.benchmark.causal_norm import causal_ewma
from src.benchmark.fa_calibration import Case
from src.spectral.features import extract

FILES = (7, 8, 10, 11, 13, 14)
DEST = ROOT / "continuous"


def features(i):
    path = DEST / f"chb{i:02}.npz"
    if not path.exists():
        p = next(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
        x, y = excerpt(p, continuous=True)
        np.savez(path, *extract(x), y)
        print("features", p, len(y), flush=True)
    with np.load(path) as data:
        return tuple(torch.from_numpy(a).float() for a in data.values())


def stream(i, z, y):
    # Case reads a single file with one contiguous recording.
    path = DEST / f"chb{i:02}_probs.npz"
    np.savez(
        path,
        cat=y.numpy() * 4,
        block_idx=np.zeros(len(y)),
        CP=np.zeros(len(y)),
        CP_logit=causal_ewma(z),
    )
    case = Case(path)
    return case, case.score_stream("CP", 10, 3)


def calibrate(validation):
    options = []
    duration = sum(b - a for c, _ in validation for a, b in c.bounds)
    for t in np.arange(0, 0.401, 0.005):
        rows = [c.evaluate(s, t) for c, s in validation]
        rate = sum(r["false_alarms"] for r in rows) / sum(r["hours"] for r in rows)
        sens = np.mean([r["detected"] / r["seizures"] for r in rows])
        if sum(r["alarm_s"] for r in rows) <= 0.05 * duration:
            options.append((sens, t, rate))
    return [max(q for q in options if q[2] <= budget)[1] for budget in BUDGETS]


def main(slower=False):
    DEST.mkdir(parents=True, exist_ok=True)
    for i in FILES:
        features(i)
    output = "slower_events.csv" if slower else "events.csv"
    with (DEST / output).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "mode",
                "seed",
                "budget",
                "patient",
                "tail",
                "detected",
                "seizures",
                "false_alarms",
                "hours",
                "alarm_s",
                "latencies",
            ]
        )
        for mode, steps in (
            [("tri", 80)]
            if slower
            else [
                ("tri", 80),
                ("tri", 240),
                ("dual", 80),
                ("change", 80),
                ("repeat", 80),
                ("shared", 80),
                ("onset", 80),
            ]
        ):
            for seed in SEEDS:
                lr = 0.001 if slower else 0.002
                name = f"{mode}_{seed}_{lr}_{steps}"
                net = model_for(mode).eval()
                net.load_state_dict(
                    torch.load(
                        ROOT / (name + ".pt"), map_location="cpu", weights_only=True
                    )
                )
                scores = {}
                streams = []
                for i in FILES:
                    r = features(i)
                    scores[i] = score(net, mode, r).mean(1)
                    streams.append(stream(i + 200 if slower else i, scores[i], r[-1]))
                    del r
                np.savez(
                    DEST / (name + ".npz"), **{str(i): v for i, v in scores.items()}
                )
                thresholds = calibrate(streams[:2])
                for budget, t in zip(BUDGETS, thresholds, strict=True):
                    for i, (case, s) in zip(FILES[2:], streams[2:], strict=True):
                        row = case.evaluate(s, t, latencies=True)
                        w.writerow(
                            [
                                "tri-slower" if slower else mode + str(steps),
                                seed,
                                budget,
                                i,
                                t,
                                *[
                                    row[k]
                                    for k in (
                                        "detected",
                                        "seizures",
                                        "false_alarms",
                                        "hours",
                                        "alarm_s",
                                        "latencies_s",
                                    )
                                ],
                            ]
                        )
                print(name, thresholds, flush=True)
                f.flush()


if __name__ == "__main__":
    import sys

    main("--slower" in sys.argv)
