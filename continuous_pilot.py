"""Full CHB files. Tune only on 01-08, reserve 10/11/13/14 for final evaluation."""

import csv
from pathlib import Path

import numpy as np
import torch
from torch.nn import functional as F

from fusion_pilot import excerpt
from short_features import paths
from src.benchmark.causal_norm import causal_ewma
from src.benchmark.fa_calibration import STATS, Case, choose

torch.set_num_threads(1)
OUT = Path("results/continuous")
BUDGETS = (0.5, 1, 2)
TAILS = (0.30, 0.20, 0.10, 0.05, 0.02, 0.01, 0.005, 0.001, 0.0001, 0.00001, 1e-8, 0.0)


def features(p):
    cache = OUT / (p.stem + ".npz")
    if not cache.exists():
        raw, y = excerpt(p, raw_256=True, continuous=True)
        # One-second channel amplitudes and first/second difference energies.
        v = []
        for x in np.array_split(raw, 32):
            d = np.diff(x, axis=2)
            v.append(
                np.concatenate(
                    [np.log(z.std(2).clip(0.01)) for z in (x, d, np.diff(d, axis=2))], 1
                )
            )
        np.savez(cache, x=np.concatenate(v), y=y.astype("f"))
    with np.load(cache) as a:
        return torch.from_numpy(a["x"]), torch.from_numpy(a["y"])


def train(data, lr):
    x, y = map(torch.cat, zip(*data))
    sd, mu = torch.std_mean(x, 0)
    x = (x - mu) / sd.clamp_min(0.01)
    w = torch.zeros(x.shape[1], requires_grad=True)
    b = torch.zeros((), requires_grad=True)
    opt = torch.optim.AdamW([w, b], lr=lr)
    pos = (1 - y.mean()) / y.mean()
    for epoch in range(1, 61):
        opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(x @ w + b, y, pos_weight=pos)
        loss.backward()
        opt.step()
        if epoch in (15, 30, 60):
            yield (
                epoch,
                lambda v: (
                    ((v - mu) / sd.clamp_min(0.01)) @ w.detach() + b.detach()
                ).numpy(),
            )


def evaluate(p, y, z, tag="linear"):
    dest = OUT / (p.stem + "_" + tag + "_probs.npz")
    np.savez(
        dest,
        cat=y.numpy() * 4,
        block_idx=np.zeros(len(y)),
        CP=np.zeros(len(y)),
        CP_logit=causal_ewma(z),
    )
    case = Case(dest)
    stream = case.score_stream("CP", 10, 3)
    return [case.evaluate(stream, t, latencies=True) for t in TAILS]


def main():
    OUT.mkdir(exist_ok=True, parents=True)
    files = paths() + [
        next(Path("data/pilot").glob(f"*/chb{i}/*.edf")) for i in (10, 11, 13, 14)
    ]
    data = []
    for p in files:
        data.append(features(p))
        print(p.stem, len(data[-1][1]), flush=True)
    grid = {}
    for fold in range(4):
        fit = [data[i] for i in range(8) if i % 4 != fold]
        for lr in (0.001, 0.003, 0.01):
            for epoch, predict in train(fit, lr):
                rows = grid.setdefault((lr, epoch), [])
                for j in (fold, fold + 4):
                    x, y = data[j]
                    rows.append(evaluate(files[j], y, predict(x)))

    def summary(rows):
        g = np.array([[[r[s] for s in STATS] for r in patient] for patient in rows])
        picks = [choose(g.sum(0), b)[0] for b in BUDGETS]
        return np.mean(g[:, picks, 1] / g[:, picks, 0]), picks

    val = {k: summary(v) for k, v in grid.items()}
    lr, epoch = max(val, key=lambda k: val[k][0])
    print(val, flush=True)
    picks = val[lr, epoch][1]
    with (OUT / "validation.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["lr", "epoch", "S", "tail05", "tail1", "tail2"])
        for k, (s, indices) in val.items():
            writer.writerow([*k, s, *[TAILS[i] for i in indices]])
    with (OUT / "test.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["patient", "lr", "epoch", "budget", "tail", *STATS, "latencies"]
        )
        for n, predict in train(data[:8], lr):
            if n == epoch:
                for j in range(8, 12):
                    x, y = data[j]
                    rows = evaluate(files[j], y, predict(x))
                    for budget, i in zip(BUDGETS, picks):
                        r = rows[i]
                        writer.writerow(
                            [
                                files[j].stem,
                                lr,
                                n,
                                budget,
                                TAILS[i],
                                *[r[s] for s in STATS],
                                r["latencies_s"],
                            ]
                        )
                break


if __name__ == "__main__":
    main()
