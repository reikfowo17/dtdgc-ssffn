"""Causal temporal and spatial baselines with recording-local standardization."""

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from b4_onset import recordings
from background_continuous import OUT, SEEDS
from baseline_study import batches, prepare, split
from competitive_train import DEST
from fusion_pilot import excerpt
from src.spectral.features import extract


def features(p):
    x = torch.log10((10**p).mean(-1) + 0.01)
    t = torch.arange(len(x))
    end = (t - 30).clamp_min(30).minimum(t)
    start = (end - 600).clamp_min(0)

    def mean(a):
        total = F.pad(a.double().cumsum(0), (0, 0, 0, 0, 1, 0))
        return (
            (total[end] - total[start]) / (end - start).clamp_min(1)[:, None, None]
        ).float()

    mu = mean(x)
    std = (mean(x.square()) - mu.square()).clamp_min(0.04).sqrt()
    z = ((x - mu) / std).clamp(-8, 8)
    z[:30] = 0

    def spatial(a):
        return torch.cat(
            [a.mean(1), a.topk(3, 1).values.mean(1), a.amin(1), a.std(1)], 1
        )

    return torch.cat([spatial(z), spatial(x), spatial(z - z.mean(2, keepdim=True))], 1)


def continuous(path):
    cache = DEST / (path.stem + ".features.npy")
    if not cache.exists():
        x, y = excerpt(path, continuous=True)
        p, _ = extract(x, power_only=True)
        np.save(
            cache,
            torch.cat(
                [features(torch.tensor(p).float()), torch.tensor(y).float()[:, None]], 1
            ).numpy(),
        )
    data = torch.from_numpy(np.load(cache))
    return data[:, :-1], data[:, -1]


class Temporal(nn.Module):
    def __init__(self, size, temporal):
        super().__init__()
        layers = [nn.BatchNorm1d(size), nn.Conv1d(size, 32, 1), nn.GELU()]
        if temporal:
            for d in (1, 2, 4):
                layers.extend(
                    [
                        nn.ConstantPad1d((2 * d, 0), 0),
                        nn.Conv1d(32, 32, 3, dilation=d),
                        nn.GELU(),
                        nn.Dropout(0.2),
                    ]
                )
        self.net = nn.Sequential(*layers, nn.Dropout(0.3), nn.Conv1d(32, 1, 1))

    def forward(self, x):
        return self.net(x.transpose(1, 2))[:, 0]


def fit(records, mode, seed):
    torch.manual_seed(seed)
    temporal = mode != "spatial"
    xs, ys = zip(*records, strict=True)
    size = xs[0].shape[1]
    net = Temporal(size, temporal)
    opt = torch.optim.AdamW(net.parameters(), lr=0.002)
    idx, pos = batches(ys, "balanced", 300, 32, seed)
    y = torch.cat(ys)
    length = 15 if temporal else 1
    windows = torch.cat(
        [
            F.pad(x, (0, 0, length - 1, 0)).unfold(0, length, 1).transpose(1, 2)
            for x in xs
        ]
    )
    for ix in idx:
        opt.zero_grad()
        z = net(windows[ix])[:, -1]
        loss = F.binary_cross_entropy_with_logits(z, y[ix], pos_weight=pos)
        loss.backward()
        opt.step()
    return net.eval()


def run():
    DEST.mkdir(exist_ok=True, parents=True)
    paths = split()[0]
    records = [continuous(path) for path in paths[:6]]
    for path in paths[6:]:
        p, _, _, y = prepare(path)
        records.append((features(p), y))
    nets = {}
    for mode in ("spatial", "tcn", "tcn_chb"):
        for seed in SEEDS:
            nets[f"{mode}_{seed}"] = fit(
                records[:6] if mode == "tcn_chb" else records, mode, seed
            )
        print(mode, flush=True)
    with torch.inference_mode():
        for _, _, path in recordings():
            x, y = continuous(path)
            with np.load(OUT / (path.stem + ".npz")) as old:
                np.testing.assert_array_equal(y.numpy(), old["y"])
            pred = {k: net(x[None])[0].numpy() for k, net in nets.items()}
            np.savez(
                DEST / (path.stem + ".temporal.npz"),
                **pred,
                anomaly=x[:, :10].abs().amax(1).numpy(),
                focal=x[:, 10:20].amax(1).numpy(),
            )
            print(path.stem, flush=True)


if __name__ == "__main__":
    run()
