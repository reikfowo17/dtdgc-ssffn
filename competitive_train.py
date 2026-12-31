"""Train matched spectral detectors and cache continuous logits for replay."""

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from b4_onset import onset_mask, recordings
from background_continuous import OUT, SEEDS, inputs, predict
from background_study import fit, references
from baseline_study import batches, prepare, split
from fusion_pilot import excerpt
from src.spectral.adaptive_background import AdaptiveBackground
from src.spectral.bands import mirror_index
from src.spectral.features import extract

DEST = OUT / "competitive"


def full(path):
    x, y = excerpt(path, continuous=True)
    p, b = extract(x, power_only=True)
    p, b, y = (torch.tensor(a, dtype=torch.float32) for a in (p, b, y))
    return p, references(p, b, False), y


def resample(idx, labels, width, count, seed):
    """Replace up to count positive draws per batch with early positives."""
    gen = torch.Generator().manual_seed(500 + seed)
    pool = onset_mask(labels, width).nonzero().flatten()
    positive = torch.cat(labels)[idx].bool()
    mask = positive & (positive.cumsum(1) <= count)
    out = idx.clone()
    out[mask] = pool[torch.randint(len(pool), (int(mask.sum()),), generator=gen)]
    return out


class Pooled(AdaptiveBackground):
    """Learn evidence per channel then aggregate focal and widespread changes."""

    def __init__(self):
        super().__init__("B4")
        self.neck = nn.Sequential(nn.Dropout(0.25), nn.Linear(32, 32), nn.GELU())

    def encode(self, parts):
        x = torch.cat([parts[n] for n in self.names], 2)
        h = F.gelu(self.lift(self.norm(x.flatten(0, 1)))).view(len(x), 18, -1)
        return self.neck(torch.cat([h.mean(1), h.topk(3, dim=1).values.mean(1)], 1))


def train(records, mode, seed):
    torch.manual_seed(seed)
    net = Pooled() if mode == "pool" else AdaptiveBackground("B4")
    opt = torch.optim.AdamW(net.parameters(), lr=0.002)
    labels = [r[-1] for r in records]
    p, b, y = map(torch.cat, zip(*records, strict=True))
    sampling = (
        "balanced"
        if mode in ("balanced", "full", "pool", "augment", "hard", "chb")
        else "random"
    )
    steps = 80 if mode.startswith("early") else 240
    idx, pos = batches(labels, sampling, steps, 16, seed)
    if mode.startswith("early"):
        idx = resample(idx, labels, 10, int(mode[-1]), seed)
        print(mode, seed, int(onset_mask(labels, 10)[idx].sum()), flush=True)
    mirror = mirror_index()
    for j, ix in enumerate(idx):
        if mode == "hard" and j == 120:
            net.eval()
            with torch.no_grad():
                logits = torch.cat(
                    [net(a, c) for a, c in zip(p.split(128), b.split(128), strict=True)]
                )
                hard = (
                    logits.masked_fill(y.bool(), -torch.inf).topk(len(y) // 20).indices
                )
                rest = idx[j:]
                mask = (y[rest] == 0) & (torch.rand(rest.shape) < 0.4)
                rest[mask] = hard[torch.randint(len(hard), (int(mask.sum()),))]
            net.train()
        a, c = p[ix], b[ix]
        if mode == "augment":
            flip = torch.rand(len(ix)) < 0.5
            a[flip], c[flip] = a[flip][:, mirror], c[flip][:, mirror]
            shift = 0.2 * torch.randn(len(ix), 1, 1, 1)
            a, c = a + shift, c + shift
        opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(a, c), y[ix], pos_weight=pos)
        loss.backward()
        opt.step()
    return net.eval()


def run():
    DEST.mkdir(parents=True, exist_ok=True)
    records = []
    paths = split()[0]
    for path in paths:
        p, b, _, y = prepare(path)
        records.append((p, references(p, b, False), y))
    extended = [full(path) for path in paths[:6]] + records[6:]
    nets = {}
    for mode in (
        "B0",
        "B1",
        "B4",
        "early1",
        "early2",
        "long",
        "balanced",
        "full",
        "pool",
        "augment",
        "hard",
        "chb",
    ):
        for s in SEEDS:
            if mode.startswith("B"):
                net = fit(records, mode, s)
            else:
                data = (
                    records
                    if mode in ("early1", "early2", "long", "balanced")
                    else extended
                )
                net = train(data[:6] if mode == "chb" else data, mode, s)
            nets[f"{mode}_{s}"] = net
        print(mode, flush=True)
    for i, kind, path in recordings():
        dest = DEST / (path.stem + ".npz")
        data = predict(nets, *inputs(i, kind, path))
        with np.load(OUT / dest.name) as old:
            for k in old.files:
                np.testing.assert_allclose(data[k], old[k], rtol=1e-6, atol=1e-6)
        np.savez(dest, **data)
        print(path.stem, flush=True)


if __name__ == "__main__":
    run()
