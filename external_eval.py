"""Within-cohort cross-validation using the fixed CHB pilot recipe."""

from pathlib import Path
import csv, sys
import numpy as np
import torch
from torch.nn import functional as F
from external_features import D, CASES
from screen import features, select, train, metrics
from src.spectral.model import SpectralNet
from src.baselines import TCN


def run_baseline(records, test, seed, raw):
    torch.manual_seed(seed)
    net = TCN() if raw else SpectralNet()
    opt = torch.optim.AdamW(net.parameters(), lr=0.002)
    x = torch.cat([r[0] for r in records])
    y = torch.cat([r[-1] for r in records])
    pos = (1 - y).sum() / y.sum()

    def logits(x):
        z = net(x)
        return z[:, 1] - z[:, 0] if raw else z

    torch.manual_seed(seed + 100)
    for idx in torch.randint(len(y), (80, 16 if raw else 128)):
        opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(
            logits(x[idx]), y[idx], pos_weight=pos
        )
        loss.backward()
        opt.step()
    net.eval()
    with torch.no_grad():
        return [
            torch.cat([logits(part) for part in r[0].split(32)]).numpy() for r in test
        ]


def main(dataset, raw, small=False):
    ids = CASES[dataset]
    if raw:
        data = []
        for name in ids:
            x = torch.from_numpy(np.load(D / (name + ".raw.npy")))
            x = (x - x.mean(-1, keepdim=True)) / x.std(-1, keepdim=True).clamp_min(1.0)
            with np.load(D / (name + ".excerpt.npz")) as f:
                y = torch.tensor(f["arr_3"]).float()
            data.append((x, y))
    else:
        data = [features(D / (name + ".edf")) for name in ids]
    Path("results").mkdir(exist_ok=True)
    suffix = "tcn" if raw else "small" if small else "tri"
    with open(f"results/{dataset}_{suffix}.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["mode", "seed", "patient", "seconds", "positive", "auc", "ap"])
        for mode in (
            ["TCN"] if raw else ["baseline", "multi+balanced"] if small else ["baseline", "multi+balanced", "spectral", "balanced"]
        ):
            records = data if raw else [select(r, mode) for r in data]
            for seed in (7,) if raw or small else (7, 11, 19):
                values = []
                for fold in range(4):
                    keep = [i for i in range(8) if i % 4 != fold]
                    held = [fold, fold + 4]
                    fit = [records[i] for i in keep]
                    test = [records[i] for i in held]
                    if raw or mode == "spectral":
                        scores = run_baseline(fit, test, seed, raw)
                    else:
                        net = train(fit, mode, seed, 16 if small else 128)
                        with torch.no_grad():
                            scores = [net(*r[:-1]).numpy() for r in test]
                    for i, score in zip(held, scores, strict=True):
                        y = records[i][-1]
                        value = metrics(score, y)
                        writer.writerow(
                            [mode, seed, ids[i], len(y), int(y.sum()), *value]
                        )
                        values.append(value)
                    f.flush()
                print(dataset, mode, seed, np.mean(values, 0), flush=True)


if __name__ == "__main__":
    torch.set_num_threads(1)
    main(sys.argv[1], "tcn" in sys.argv, "small" in sys.argv)
