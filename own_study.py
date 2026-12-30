"""Controlled Tri and DTDGC experiments on cached EEG excerpts."""

import argparse
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from baseline_study import MODELS, batches, load_raw, normalize, prepare, split
from src.spectral.three_branch import TRI, ThreeBranchNet, branch_loss

ROOT = Path("results/own")
SEEDS = (7, 11, 23)
VARIANTS = ("tri", "shared", "onset", "dual", "change", "repeat", "joint")


def onset_weights(labels):
    """Double the first ten positive seconds of each event, conserving positive mass."""
    weights = []
    for y in labels:
        t = torch.arange(len(y))
        last_negative = torch.where(y == 0, t, -1).cummax(0).values
        weights.append(1 + ((t - last_negative <= 10) & (y == 1)).float())
    w = torch.cat(weights)
    positive = torch.cat(labels).bool()
    w[positive] /= w[positive].mean()
    return w


def benchmark_dtdgc():
    net = MODELS["dtdgc"](width=64, features=56, cwt="scales150", temporal="moderntcn")
    assert sum(p.numel() for p in net.parameters()) == 1414821
    return net


class Joint(nn.Module):
    """Spectral hidden states modulate the fused DTDGC representation before classification."""

    def __init__(self, full=False):
        super().__init__()
        self.dual = ThreeBranchNet(TRI[1:])
        self.raw = benchmark_dtdgc() if full else MODELS["dtdgc"]()
        self.gate = nn.Linear(64, 112 if full else 32)
        nn.init.zeros_(self.gate.weight)
        nn.init.zeros_(self.gate.bias)

    def forward(self, power, back, rep, x):
        v = torch.log10(10**power + 1e-2)
        base = torch.log10(10**back + 1e-2)[..., None]
        parts = {"power": v.flatten(2), "change": (v - base).flatten(2), "rep": rep}
        hidden = [b.encode(parts) for b in self.dual.branches]
        spectral = [b.head(h) for b, h in zip(self.dual.branches, hidden, strict=True)]
        fused = self.raw.fuse(x)
        gate = 1 + torch.tanh(self.gate(torch.cat(hidden, 1)))
        logits = self.raw.classifier((fused * gate[:, :, None]).flatten(1))
        return torch.cat([*spectral, logits[:, 1:] - logits[:, :1]], 1)


def model_for(mode):
    if mode == "joint":
        return Joint()
    branches = {"dual": TRI[1:], "change": TRI[1:2], "repeat": TRI[2:]}
    if mode == "no_rep":
        return ThreeBranchNet(TRI[:2])
    if mode in ("recent", "magnitude"):
        return ThreeBranchNet(TRI[1:2])
    return ThreeBranchNet(branches.get(mode, TRI))


def predict(net, mode, inputs):
    p, b, r = inputs[:3]
    if mode in ("recent", "magnitude"):
        v = torch.log10(10**p + 1e-2)
        deviation = (v - b[..., 0, None]) / b[..., 1, None]
        if mode == "magnitude":
            deviation = deviation.abs()
        parts = {"power": v.flatten(2), "change": deviation.flatten(2)}
        return net.branches[0](parts)[:, None]
    if mode == "shared":
        b = (b + b.median(1, keepdim=True).values) / 2
    if mode == "joint":
        return net(p, b, r, inputs[3])
    return net.each(p, b, r)


def train(records, mode, seed, checkpoints, lr=0.002):
    torch.manual_seed(seed)
    net = model_for(mode)
    optim = torch.optim.AdamW(net.parameters(), lr=lr)
    labels = [r[-1] for r in records]
    idx, pos = batches(labels, "random", max(checkpoints), 16, seed)
    y = torch.cat(labels)
    selected, inverse = idx.unique(return_inverse=True)
    inputs = []
    for items in zip(*(r[:-1] for r in records), strict=True):
        offset = 0
        sampled = []
        for item in items:
            use = (
                selected[(selected >= offset) & (selected < offset + len(item))]
                - offset
            )
            sampled.append(item[use])
            offset += len(item)
        inputs.append(torch.cat(sampled))
    weights = onset_weights(labels) if mode == "onset" else None
    losses = []
    for step, ix in enumerate(idx, 1):
        net.train()
        optim.zero_grad()
        z = predict(net, mode, [a[inverse[step - 1]] for a in inputs])
        target = y[ix]
        if weights is None:
            loss = branch_loss(z, target, pos)
        else:
            loss = F.binary_cross_entropy_with_logits(
                z.mean(1), target, pos_weight=pos, weight=weights[ix]
            )
            loss += F.binary_cross_entropy_with_logits(
                z,
                target[:, None].expand_as(z),
                pos_weight=pos,
                weight=weights[ix, None],
            )
        loss.backward()
        optim.step()
        losses.append(loss.item())
        if step in checkpoints:
            yield step, net.eval(), losses


def record(p, raw):
    power, back, rep, y = prepare(p)
    if raw:
        return power, back, rep, normalize(load_raw(p), "running"), y
    return power, back, rep, y


@torch.inference_mode()
def score(net, mode, r):
    return torch.cat(
        [
            predict(net, mode, part)
            for part in zip(*(x.split(32) for x in r[:-1]), strict=True)
        ]
    ).numpy()


def run(modes, seeds):
    ROOT.mkdir(parents=True, exist_ok=True)
    fit, test = split()
    for mode in modes:
        records = [record(p, mode == "joint") for p in fit + test]
        configs = (
            [(0.002, [80, 240]), (0.001, [80, 240]), (0.003, [80, 240])]
            if mode == "tri"
            else [(0.002, [80])]
        )
        for lr, steps in configs:
            for seed in seeds:
                prefix = f"{mode}_{seed}_{lr}"
                if all((ROOT / f"{prefix}_{n}.npz").exists() for n in steps):
                    continue
                for n, net, loss in train(records[: len(fit)], mode, seed, steps, lr):
                    output = {
                        "loss": loss,
                        "params": sum(p.numel() for p in net.parameters()),
                    }
                    for p, r in zip(test, records[len(fit) :], strict=True):
                        z = score(net, mode, r)
                        assert np.isfinite(z).all()
                        output[p.stem] = z
                        output["y_" + p.stem] = r[-1].numpy()
                    torch.save(net.state_dict(), ROOT / f"{prefix}_{n}.pt")
                    np.savez(ROOT / f"{prefix}_{n}.npz", **output)
                    print(prefix, n, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("modes", nargs="+", choices=VARIANTS)
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    args = parser.parse_args()
    run(args.modes, args.seeds)
