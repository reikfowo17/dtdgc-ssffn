"""Patient-disjoint mixed-cohort CPU pilot. Run from repository root."""

import argparse
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from external_features import CASES, D
from fusion_pilot import excerpt, prepare
from short_features import paths
from src.models import BASELINES, DTDGC
from src.spectral.model import SpectralNet
from src.spectral.three_branch import ThreeBranchNet, branch_loss

OUT = Path("results/baselines")
MODELS = dict(BASELINES, dtdgc=DTDGC)
torch.set_num_threads(1)


def split():
    groups = [paths()] + [[D / (n + ".edf") for n in names] for names in CASES.values()]
    return ([p for g in groups for p in g[:6]], [p for g in groups for p in g[6:]])


def load_raw(p):
    cache = p.with_suffix(".raw.npy")
    if not cache.exists():
        x, y = excerpt(p, raw_256=True)
        assert np.array_equal(y, prepare(p)[-1].numpy())
        np.save(cache, x)
    return torch.from_numpy(np.load(cache, mmap_mode="c"))


def normalize(x, mode, stats=None):
    if mode == "channel":
        mu, sd = stats
    elif mode == "running":
        n = torch.arange(1, len(x) + 1)[:, None, None]
        mu = x.mean(-1, True).cumsum(0) / n
        sd = (x.square().mean(-1, True).cumsum(0) / n - mu.square()).clamp_min(0).sqrt()
    elif mode.startswith("span"):
        width = int(mode[4:])
        end = torch.arange(1, len(x) + 1)
        start = (end - width).clamp_min(0)

        def average(v):
            prefix = torch.cat([torch.zeros_like(v[:1]), v.double().cumsum(0)])
            return (
                (prefix[end] - prefix[start]) / (end - start)[:, None, None]
            ).float()

        mu = average(x.mean(-1, True))
        sd = (average(x.square().mean(-1, True)) - mu.square()).clamp_min(0).sqrt()
    elif mode == "mad":
        # Trailing median of per-second centers and MADs.
        def trailing(v):
            return torch.stack(
                [v[max(0, i - 59) : i + 1].median(0).values for i in range(len(v))]
            )

        center = x.median(-1, True).values
        mu = trailing(center)
        sd = 1.4826 * trailing((x - center).abs().median(-1, True).values)
    else:
        sd, mu = torch.std_mean(x, -1, keepdim=True)
    return (x - mu) / sd.clamp_min(1.0)


def batches(labels, mode, steps, batch, seed):
    y = torch.cat(labels)
    ids = torch.repeat_interleave(
        torch.arange(len(labels)), torch.tensor(list(map(len, labels)))
    )
    gen = torch.Generator().manual_seed(seed + 100)
    if mode == "random":
        idx = torch.randint(len(y), (steps, batch), generator=gen)
        prior = y.mean()
    else:
        group = ids * 2 + y.long() if mode == "balanced" else ids
        w = 1 / group.bincount()[group]
        idx = torch.multinomial(w, steps * batch, True, generator=gen).view(
            steps, batch
        )
        prior = (w * y).sum() / w.sum()
    return idx, (1 - prior) / prior


def fit(model, xs, labels, lr, steps, sample, seed, batch, amplitude=False, lazy=False):
    torch.manual_seed(seed)
    raw = model in MODELS
    net = (
        MODELS[model]()
        if raw
        else SpectralNet()
        if model == "spectral"
        else ThreeBranchNet()
    )
    if amplitude:
        net.amp = nn.Linear(18, 1)
        nn.init.zeros_(net.amp.weight)
        nn.init.zeros_(net.amp.bias)
    opt = torch.optim.AdamW(net.parameters(), lr=lr)
    idx, pos = batches(labels, sample, max(steps), batch, seed)
    y = torch.cat(labels)
    # Gather only the windows actually sampled by this fit.
    selected, inverse = idx.unique(return_inverse=True)
    train = []
    for v in xs:
        parts = []
        offset = 0
        for record in v[: len(labels)]:
            local = (
                selected[(selected >= offset) & (selected < offset + len(record))]
                - offset
            )
            parts.append(record[local])
            offset += len(record)
        train.append(torch.cat(parts))
    losses = []

    def forward(args):
        if model == "spectral":
            return net(args[0])
        if not raw:
            return net.each(*args)
        z = net(normalize(args[0], "window") if lazy else args[0])
        score = z[:, 1] - z[:, 0]
        return score + net.amp(args[1]).flatten() if amplitude else score

    start = time.perf_counter()
    for i, ix in enumerate(idx, 1):
        net.train()
        opt.zero_grad()
        z = forward([v[inverse[i - 1]] for v in train])
        loss = (
            F.binary_cross_entropy_with_logits(z, y[ix], pos_weight=pos)
            if model != "tri"
            else branch_loss(z, y[ix], pos)
        )
        loss.backward()
        opt.step()
        losses.append(loss.item())
        if i in steps:
            net.eval()
            elapsed = time.perf_counter() - start
            scores = {}
            with torch.inference_mode():
                for j in range(len(labels), len(xs[0])):
                    scores[j] = torch.cat(
                        [forward(parts) for parts in zip(*(v[j].split(32) for v in xs))]
                    ).numpy()
            yield i, net, scores, losses, elapsed, time.perf_counter() - start - elapsed
            start = time.perf_counter() - elapsed


def main(a):
    print("Development only: seizure-centered excerpts, not continuous validation.")
    OUT.mkdir(parents=True, exist_ok=True)
    train, test = split()
    ps = train + test
    data = list(map(prepare, ps))
    ys = [v[-1] for v in data]
    raw = list(map(load_raw, ps)) if any(m in MODELS for m in a.models) else []
    out = (
        OUT if a.stride == 1 and a.batch == 16 else OUT / f"stride{a.stride}_b{a.batch}"
    )
    out.mkdir(exist_ok=True)
    for j in range(len(train), len(ps)):
        ys[j] = ys[j][:: a.stride]
        assert 0 < ys[j].sum() < len(ys[j])
    for model in a.models:
        for spec in a.variants:
            sample = spec if spec in ("patient", "balanced") else "random"
            stats = None
            if spec == "channel":
                sd, mu = torch.std_mean(
                    torch.cat(raw[: len(train)]), (0, 2), keepdim=True
                )
                stats = mu, sd
            lazy = model in MODELS and spec in ("window", "patient", "balanced")
            if lazy:
                xs = [raw]
            elif model in MODELS:
                xs = [[normalize(x, spec, stats) for x in raw]]
                if spec == "amp":
                    xs.append([x.std(-1).clamp_min(1).log() - 3 for x in raw])
            else:
                xs = list(zip(*[v[:-1] for v in data]))
            xs = [
                list(v[: len(train)]) + [x[:: a.stride] for x in v[len(train) :]]
                for v in xs
            ]
            for seed in a.seeds:
                for lr in a.lr:
                    name = f"{model}_{spec}_{seed}_{lr}"
                    if all((out / f"{name}_{s}.npz").exists() for s in a.steps):
                        continue
                    print("start", name, flush=True)
                    for step, net, scores, losses, seconds, infer in fit(
                        model,
                        xs,
                        ys[: len(train)],
                        lr,
                        a.steps,
                        sample,
                        seed,
                        a.batch,
                        spec == "amp",
                        lazy,
                    ):
                        d = {
                            "loss": losses,
                            "train_s": seconds,
                            "infer_s": infer,
                            "batch": a.batch,
                            "params": sum(p.numel() for p in net.parameters()),
                        }
                        for j, z in scores.items():
                            assert np.isfinite(z).all()
                            d[ps[j].stem] = z
                            d["y_" + ps[j].stem] = ys[j].numpy()
                        base = out / f"{name}_{step}"
                        torch.save(net.state_dict(), str(base) + ".pt")
                        np.savez(str(base) + ".npz", **d)
                        print(name, step, seconds, infer, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("models", nargs="+", choices=[*MODELS, "tri", "spectral"])
    p.add_argument(
        "--variants",
        nargs="+",
        default=["window"],
        choices=[
            "window",
            "channel",
            "running",
            "mad",
            "amp",
            "patient",
            "balanced",
            "span4",
            "span8",
            "span16",
        ],
    )
    p.add_argument("--lr", type=float, nargs="+", default=[0.002])
    p.add_argument("--steps", type=int, nargs="+", default=[80])
    p.add_argument("--seeds", type=int, nargs="+", default=[7])
    p.add_argument("--batch", type=int, default=16)
    p.add_argument("--stride", type=int, default=1)
    main(p.parse_args())
