"""Development only. Four-fold results on seizure-centered excerpts from 24 patients."""

import csv

import numpy as np
import torch

from baseline_report import metrics
from baseline_study import CASES, D, batches, paths, prepare
from own_study import ROOT, SEEDS
from src.spectral.adaptive_background import CONFIG, AdaptiveBackground, references
from src.spectral.three_branch import branch_loss

DEST = ROOT / "background"
STEPS = 80


def fit(records, name, seed, *, weights=None):
    torch.manual_seed(seed)
    net = AdaptiveBackground(name)
    optim = torch.optim.AdamW(net.parameters(), lr=0.002)
    p, ref, y = zip(*records, strict=True)
    idx, pos = batches(y, "random", STEPS, 16, seed)
    power, base, target = map(torch.cat, (p, ref, y))
    for ix in idx:
        optim.zero_grad()
        logits = net(power[ix], base[ix])
        if weights is None:
            loss = branch_loss(logits[:, None], target[ix], pos)
        else:
            loss = torch.nn.functional.binary_cross_entropy_with_logits(
                logits, target[ix], pos_weight=pos, weight=weights[ix]
            )
        loss.backward()
        optim.step()
    return net.eval()


def run():
    DEST.mkdir(exist_ok=True, parents=True)
    groups = {
        "chb": paths(),
        **{k: [D / (s + ".edf") for s in subjects] for k, subjects in CASES.items()},
    }
    files = [(k, p) for k, group in groups.items() for p in group]
    assert len({p.stem for _, p in files}) == 24
    cache = [prepare(p) for _, p in files]
    previous = ROOT / "replication.csv"
    baseline = {}
    if previous.exists():
        with previous.open() as f:
            baseline = {
                (r["patient"], int(r["seed"])): float(r["ap"])
                for r in csv.DictReader(f)
                if r["model"] == "change"
            }
    with (DEST / "folds.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            ["model", "cohort", "patient", "fold", "seed", "params", "auc", "ap", "bce"]
        )
        for robust in (False, True):
            records = [(p, references(p, b, robust), y) for p, b, _, y in cache]
            for name, (_, _, clip) in CONFIG.items():
                if robust != clip:
                    continue
                results = []
                for fold in range(4):
                    train = [r for j, r in enumerate(records) if j % 4 != fold]
                    for seed in SEEDS:
                        net = fit(train, name, seed)
                        params = sum(p.numel() for p in net.parameters())
                        pred = {}
                        for j in range(fold, len(records), 4):
                            cohort, path = files[j]
                            p, b, y = records[j]
                            with torch.inference_mode():
                                z = torch.cat(
                                    [
                                        net(a, c)
                                        for a, c in zip(
                                            p.split(32), b.split(32), strict=True
                                        )
                                    ]
                                ).numpy()
                            vals = metrics(z, y.numpy())
                            if name == "B0" and baseline:
                                np.testing.assert_allclose(
                                    vals[1], baseline[path.stem, seed], atol=1e-6
                                )
                            w.writerow(
                                [name, cohort, path.stem, fold, seed, params, *vals]
                            )
                            results.append(vals[1])
                            pred[path.stem] = z
                            pred["y_" + path.stem] = y.numpy()
                        np.savez(DEST / f"{name}_{fold}_{seed}.npz", **pred)
                f.flush()
                print(name, len(results), np.mean(results), params, flush=True)


if __name__ == "__main__":
    run()
