"""Paired patient-disjoint screening on CHB01-08. Run after short_features.py."""

from pathlib import Path
import csv
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from scipy.stats import rankdata
from scipy.signal import lfilter
from fusion_pilot import prepare
from short_features import paths
from src.spectral.three_branch import ThreeBranchNet, TRI, branch_loss

MODES = (
    "baseline",
    "global",
    "regularized",
    "patient",
    "balanced",
    "robust",
    "top3",
    "fast",
    "blend",
    "rep4",
    "rep8",
    "multi",
    "dual",
    "multi+balanced",
    "adaptive",
)


def features(path):
    p, b, r, y = prepare(path)
    with np.load(path.with_suffix(".short.npz")) as f:
        four, eight = [torch.tensor(f[k]).float() for k in ("four", "eight")]
    logp = np.log10((10 ** p.numpy()).mean(-1) + 0.01)
    fast = lfilter([1 / 30], [1, -29 / 30], logp, axis=0, zi=logp[:1] * (29 / 30))[0]
    fast = torch.from_numpy(np.concatenate([logp[:1], fast[:-1]])).float()
    return p, b, r, four, eight, fast, y


def select(record, mode):
    p, b, r, four, eight, fast, y = record
    if mode == "fast":
        b = fast
    if mode == "blend":
        b = (fast + b) / 2
    extra = {"rep4": [four], "rep8": [eight], "multi": [four, eight]}
    return p, b, torch.cat([r] + extra.get(mode.split("+")[0], []), -1), y


class LocalEvidence(nn.Module):
    def __init__(self, neck):
        super().__init__()
        self.neck = neck
        self.local = nn.Linear(16, 32)

    def forward(self, h):
        local = self.local(h.reshape(len(h), 18, 16)).topk(3, dim=1).values
        return self.neck(h) + local.mean(1)


class Pilot(ThreeBranchNet):
    def __init__(self, mode, extra):
        super().__init__(
            TRI[1:] if mode == "dual" else TRI, mode in ("regularized", "adaptive")
        )
        self.mode = mode
        if mode == "global":
            self.mix = nn.Parameter(torch.zeros(3))
        if mode == "top3":
            for b in self.branches:
                b.neck = LocalEvidence(b.neck)
        if extra:
            b = self.branches[-1]
            n = b.norm.num_features
            b.norm = nn.BatchNorm1d(n + extra)
            lift = nn.Linear(n + extra, 16)
            with torch.no_grad():
                lift.weight[:, :n].copy_(b.lift.weight)
                lift.bias.copy_(b.lift.bias)
                lift.weight[:, n:].zero_()
            b.lift = lift

    def components(self, *args):
        z, w = super().components(*args)
        if self.mode == "global":
            w = self.mix.softmax(0)
        return z, w


def train(records, mode, seed, batch_size=128):
    *xs, y = map(torch.cat, zip(*records))
    ids = torch.cat(
        [torch.full_like(r[-1], i, dtype=torch.long) for i, r in enumerate(records)]
    )
    torch.manual_seed(seed)
    model = Pilot(mode, xs[-1].size(-1) - 12)
    opt = torch.optim.AdamW(model.parameters(), lr=0.002)
    torch.manual_seed(seed + 100)
    balanced = "balanced" in mode
    if balanced or mode == "patient":
        group = ids * 2 + y.long() if balanced else ids
        prob = 1 / group.bincount()[group]
        batches = torch.multinomial(prob, 80 * batch_size, True).view(80, batch_size)
        prior = (prob * y).sum() / prob.sum()
        pos = (1 - prior) / prior
    else:
        batches = torch.randint(len(y), (80, batch_size))
        pos = (1 - y).sum() / y.sum()
    for idx in batches:
        opt.zero_grad()
        z, w = model.components(*(x[idx] for x in xs))
        loss = branch_loss(z, y[idx], pos, w)
        if mode == "regularized":
            loss = loss + (w - 1 / 3).square().sum(1).mean()
        if mode == "robust":
            per = F.binary_cross_entropy_with_logits(
                z.mean(1), y[idx], pos_weight=pos, reduction="none"
            )
            sums = torch.zeros(len(records)).scatter_add_(0, ids[idx], per)
            means = sums / ids[idx].bincount(minlength=len(records)).clamp_min(1)
            loss = loss + 0.5 * (means.max() - per.mean())
        loss.backward()
        opt.step()
    return model.eval()


def metrics(score, y):
    truth = y.numpy().astype(bool)
    n = truth.sum()
    assert np.isfinite(score).all() and 0 < n < len(y)
    auc = (rankdata(score)[truth].sum() - n * (n + 1) / 2) / (n * (len(y) - n))
    order = truth[np.argsort(-score)]
    ap = (order.cumsum() / np.arange(1, len(order) + 1))[order].mean()
    return auc, ap


if __name__ == "__main__":
    torch.set_num_threads(1)
    data = list(map(features, paths()))
    Path("results").mkdir(exist_ok=True)
    with open("results/screen.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["mode", "seed", "patient", "auc", "ap", "parameters"])
        for mode in MODES:
            rows = []
            records = [select(r, mode) for r in data]
            for seed in (7, 11, 19):
                for fold in range(4):
                    model = train(
                        [r for i, r in enumerate(records) if i % 4 != fold], mode, seed
                    )
                    with torch.no_grad():
                        for i in (fold, fold + 4):
                            *xs, y = records[i]
                            result = metrics(model(*xs).numpy(), y)
                            rows.append(result)
                            out.writerow(
                                [
                                    mode,
                                    seed,
                                    i + 1,
                                    *result,
                                    sum(p.numel() for p in model.parameters()),
                                ]
                            )
                f.flush()
            print(mode, np.mean(rows, 0), flush=True)
