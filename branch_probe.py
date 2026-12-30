"""Four-fold branch ablations and strictly historical patient normalization."""

import csv

import numpy as np
import torch

from baseline_report import metrics
from baseline_study import CASES, D, paths, prepare, split
from own_continuous import FILES, features
from own_study import ROOT, SEEDS, score, train

DEST = ROOT / "long" / "diagnostics"
MODES = ("tri", "no_rep", "recent", "magnitude")


def history(power):
    """Past 180 seconds with a 10-second gap. Use available past at startup."""
    v = torch.log10((10**power).mean(-1) + 0.01).double()
    t = torch.arange(len(v))
    end = torch.where(t > 10, t - 10, torch.zeros_like(t))
    start = (end - 180).clamp_min(0)

    def mean(a):
        c = torch.cat([torch.zeros_like(a[:1]), a.cumsum(0)])
        return (c[end] - c[start]) / (end - start).clamp_min(1)[:, None, None]

    mu = mean(v)
    sd = (mean(v.square()) - mu.square()).clamp_min(0.04).sqrt()
    # No reference yet. Use fixed constants, never future samples.
    mu[:11] = 0
    sd[:11] = 1
    return torch.stack((mu, sd), -1).float()


def variants(z):
    return {
        "tri": z.mean(1),
        "power": z[:, 0],
        "background": z[:, 1],
        "repetition": z[:, 2],
        "drop_rep": z[:, :2].mean(1),
        "drop_power": z[:, 1:].mean(1),
        "drop_background": z[:, [0, 2]].mean(1),
    }


def adapt(record):
    p, _, r, y = record
    return p, history(p), r, y


def predictions(net, mode, record):
    z = score(net, mode, record)
    if mode != "tri":
        return {mode: z.mean(1)}
    result = variants(z)
    # Keep the trained repetition branch, replacing only the repetition inputs
    # by their training batch-normalization means. Power is unchanged.
    p, b, r, y = record
    mean = net.branches[-1].norm.running_mean[-r.size(-1) :]
    result["neutral_rep"] = score(net, mode, (p, b, mean.expand_as(r), y)).mean(1)
    return result


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    cohorts = {
        "chb": paths(),
        **{k: [D / (p + ".edf") for p in names] for k, names in CASES.items()},
    }
    ps = [p for group in cohorts.values() for p in group]
    original = [prepare(p) for p in ps]
    recent = list(map(adapt, original))
    with (DEST / "folds.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "model",
                "dataset",
                "patient",
                "seed",
                "seconds",
                "positive",
                "auc",
                "ap",
                "bce",
            ]
        )
        for fold in range(4):
            for seed in SEEDS:
                for mode in MODES:
                    records = recent if mode in ("recent", "magnitude") else original
                    fit = [r for j, r in enumerate(records) if j % 4 != fold]
                    net = next(train(fit, mode, seed, [80]))[1]
                    for j in range(fold, len(ps), 4):
                        y = records[j][-1].numpy()
                        for name, v in predictions(net, mode, records[j]).items():
                            w.writerow(
                                [
                                    name,
                                    list(cohorts)[j // 8],
                                    ps[j].stem,
                                    seed,
                                    len(y),
                                    int(y.sum()),
                                    *metrics(v, y),
                                ]
                            )
                f.flush()
                print("fold", fold, seed, flush=True)

    # The continuous models train on exactly the patients used by the previous 80x16 pilot.
    models = {}
    for mode in MODES:
        records = recent if mode in ("recent", "magnitude") else original
        fit = [records[ps.index(p)] for p in split()[0]]
        for seed in SEEDS:
            models[mode, seed] = next(train(fit, mode, seed, [80]))[1]
    for i in FILES:
        record = features(i)
        adapted = adapt(record)
        out = {"y": record[-1].numpy()}
        for (mode, seed), net in models.items():
            for name, v in predictions(
                net, mode, adapted if mode in ("recent", "magnitude") else record
            ).items():
                out[f"{name}_{seed}"] = v
        np.savez(DEST / f"branches_{i}.npz", **out)
        print("continuous", i, flush=True)
        del record, adapted


if __name__ == "__main__":
    run()
