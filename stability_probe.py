"""Replay seed 11 and redistribute the same examples within each 40-step block."""

import csv

import numpy as np
import torch

from baseline_report import metrics
from full_dtdgc import sample, validation
from joint_inference import SharedWavelets
from long_joint import OUT, SEEDS, STEPS, branch_loss, build, forward, split

ROOT = OUT / "diagnostics"


def interleave(indices, y):
    # Keep each class in its original order. Space positives uniformly.
    blocks = []
    for block in indices.split(40):
        flat = block.flatten()
        mask = y[flat].bool()
        counts = torch.arange(1, len(flat) + 1) * mask.sum() // len(flat)
        positions = counts.diff(prepend=torch.zeros(1, dtype=torch.long)).bool()
        out = torch.empty_like(flat)
        out[positions] = flat[mask]
        out[~positions] = flat[~mask]
        blocks.append(out.view_as(block))
    return torch.cat(blocks)


def replay(data, draw, seed, mode):
    ix, pos = draw
    if mode == "even":
        ix = interleave(ix, data[-1])
    if mode == "shuffle":
        # Negative control for order sensitivity. Preserve the same block contents.
        gen = torch.Generator().manual_seed(2026)
        ix = torch.cat(
            [
                b.flatten()[torch.randperm(b.numel(), generator=gen)].view_as(b)
                for b in ix.split(40)
            ]
        )
    torch.manual_seed(seed)
    model = build("ungated")
    opt = torch.optim.AdamW(model.parameters(), lr=0.002)
    rows = []
    for step, i in enumerate(ix, 1):
        opt.zero_grad()
        batch = [v[i] for v in data]
        z = forward(model, "ungated", batch)
        loss = branch_loss(z, batch[-1], pos)
        loss.backward()
        norm = torch.nn.utils.get_total_norm(
            [p.grad for p in model.raw.parameters() if p.grad is not None]
        )
        rows.append(
            [
                step,
                batch[-1].sum().item(),
                loss.item(),
                norm.item(),
                batch[4].abs().max().item(),
                z[:, 2].detach().abs().max().item(),
            ]
        )
        opt.step()
        if mode == "original" and step in (100, 110, 120):
            torch.save(model.state_dict(), ROOT / f"probe_{step}.pt")
    if mode == "original":
        with np.load(OUT / f"ungated_{seed}.npz") as old:
            np.testing.assert_allclose(
                old["loss"], np.array(rows)[:, 2], atol=1e-6, rtol=1e-6
            )
    with (ROOT / f"{mode}_{seed}.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "step",
                "positives",
                "loss",
                "raw_grad_norm",
                "input_peak",
                "raw_logit_peak",
            ]
        )
        w.writerows(rows)
    torch.save(model.state_dict(), ROOT / f"{mode}_{seed}.pt")
    print(mode, seed, "done", flush=True)


@torch.inference_mode()
def evaluate(test):
    paths = {
        f"{mode}_{s}": ROOT / f"{mode}_{s}.pt"
        for mode in ("even", "shuffle")
        for s in SEEDS
    }
    paths.update({f"probe_{n}": ROOT / f"probe_{n}.pt" for n in (100, 110, 120)})
    paths["probe_160"] = ROOT / "original_11.pt"
    nets = []
    for p in paths.values():
        m = build("ungated")
        m.load_state_dict(torch.load(p, map_location="cpu", weights_only=True))
        nets.append(m.eval())
    shared = SharedWavelets([m.raw for m in nets])
    with (ROOT / "stability.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "mode",
                "patient",
                "raw_ap",
                "spectral_ap",
                "joint_ap",
                "raw_sd",
                "spectral_sd",
            ]
        )
        for p in test:
            a, b, r, _, x, y = validation(p)
            shared.check(x[:2])
            raw = torch.cat([shared(chunk) for chunk in x.split(32)], 1)
            for name, m, z in zip(paths, nets, raw, strict=True):
                d = m.dual(a, b, r)
                vals = [
                    metrics(v.numpy(), y.numpy())[1] for v in (z, d, (z + 2 * d) / 3)
                ]
                w.writerow(
                    [
                        name,
                        p.stem,
                        *vals,
                        z.std(unbiased=False).item(),
                        d.std(unbiased=False).item(),
                    ]
                )


if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    train, test = split()
    data, draws = sample(train, SEEDS, STEPS)
    for mode, seeds in [("original", [11]), ("even", SEEDS), ("shuffle", SEEDS)]:
        for seed in seeds:
            if not (ROOT / f"{mode}_{seed}.pt").exists():
                replay(data, draws[seed], seed, mode)
    evaluate(test)
