"""Run with python -m fusion_pilot after fetch_pilot.py."""

import re
from pathlib import Path

import edfio
import numpy as np
import torch
from scipy.signal import firwin, lfilter

from src.montage import CHANNELS
from src.spectral.features import extract
from src.spectral.three_branch import ThreeBranchNet

torch.set_num_threads(2)


def excerpt(path, *, raw_256=False, continuous=False):
    eeg = edfio.read_edf(path)
    channels = {}
    for sig in eeg.signals:
        channels.setdefault(sig.label.upper(), sig)
    selected = [channels[c] for c in CHANNELS]
    assert all(
        s.sampling_frequency == 256 and s.physical_dimension == "uV" for s in selected
    )
    length = len(selected[0].data) // 256

    summary = next(path.parent.glob("*summary.txt")).read_text()
    block = summary.split(path.name)[1].split("File Name:")[0]
    times = list(map(int, re.findall(r"(?:Start|End) Time:\s*(\d+) seconds", block)))
    if not times:
        if not continuous or not re.search(r"Number of Seizures in File:\s*0\b", block):
            raise ValueError(f"Missing seizure annotations for {path.name}")
    assert len(times) % 2 == 0
    y = np.zeros(length)
    for a, b in zip(times[::2], times[1::2]):
        assert 0 <= a < b <= length
        y[a:b] = 1
    start = 0 if continuous else max(0, times[0] - 300)
    stop = length if continuous else min(length, times[1] + 300)
    left = max(0, start - 1)
    raw = np.stack([s.data[left * 256 : stop * 256] for s in selected])
    if raw_256:
        return raw[:, (start - left) * 256 :].reshape(18, -1, 256).transpose(
            1, 0, 2
        ).astype("f"), y[start:stop]
    filtered = lfilter(firwin(41, 0.5), 1, raw)[:, (start - left) * 256 :: 2]
    x = filtered.reshape(18, -1, 128).transpose(1, 0, 2)
    y = y[start:stop]
    return x, y


def prepare(path):
    cache = path.with_suffix(".excerpt.npz")
    if not cache.exists():
        x, y = excerpt(path)
        print(path.stem, len(y), y.sum(), flush=True)
        np.savez(cache, *extract(x), y)
    with np.load(cache) as data:
        return tuple(torch.tensor(v, dtype=torch.float32) for v in data.values())


if __name__ == "__main__":
    records = [
        prepare(p)
        for p in sorted(Path("data/pilot/chb_mit_part1").glob("chb0[1-8]/*.edf"))
        if p.stat().st_size
    ]

    import csv

    from scipy.stats import rankdata

    assert len(records) == 8
    rows = []
    for seed in (7, 11, 19):
        for fold in range(4):
            train = [r for i, r in enumerate(records) if i % 4 != fold]
            *inputs, y = map(torch.cat, zip(*train))
            for adaptive in (False, True):
                torch.manual_seed(seed)
                net = ThreeBranchNet(adaptive=adaptive)
                opt = torch.optim.AdamW(net.parameters(), lr=0.002)
                torch.manual_seed(seed + 100)
                batches = torch.randint(len(y), (80, 128))
                for idx in batches:
                    opt.zero_grad()
                    loss = net.loss(
                        *(x[idx] for x in inputs), y[idx], (1 - y).sum() / y.sum()
                    )
                    loss.backward()
                    opt.step()
                net.eval()
                with torch.no_grad():
                    for i in (fold, fold + 4):
                        *features, labels = records[i]
                        scores = net(*features).numpy()
                        truth = labels.numpy().astype(bool)
                        n = truth.sum()
                        auc = (rankdata(scores)[truth].sum() - n * (n + 1) / 2) / (
                            n * (len(scores) - n)
                        )
                        order = truth[np.argsort(-scores)]
                        ap = (order.cumsum() / np.arange(1, len(order) + 1))[
                            order
                        ].mean()
                        rows.append((seed, i + 1, int(adaptive), auc, ap))
            print(seed, fold, flush=True)
    Path("results").mkdir(exist_ok=True)
    with open("results/fusion_results.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["seed", "patient", "adaptive", "auc", "ap"])
        writer.writerows(rows)
    scores = np.array(rows).reshape(3, 4, 2, 2, 5)[:, :, :, :, 3:]
    print(scores.mean((0, 1, 3)))
    print("paired changes by patient", np.diff(scores, axis=2).mean(0).reshape(-1, 2))
