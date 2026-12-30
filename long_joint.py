"""Extend the original 40-update study with the same batches, seeds and initializations."""

import numpy as np
import torch

from full_dtdgc import OUT as PREVIOUS
from full_dtdgc import sample
from own_study import ROOT, SEEDS, Joint, benchmark_dtdgc, branch_loss, model_for, split

OUT = ROOT / "long"
MODES = ("ungated", "dual", "tri", "change", "running")
STEPS = 160


def build(mode):
    if mode == "ungated":
        net = Joint(full=True)
        net.gate.requires_grad_(False)
        return net
    if mode == "running":
        return benchmark_dtdgc()
    return model_for(mode)


def forward(net, mode, values):
    p, b, r, _, x, _ = values
    if mode == "ungated":
        return net(p, b, r, x)
    if mode == "running":
        z = net(x)
        return z[:, 1:] - z[:, :1]
    return net.each(p, b, r)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    data, draws = sample(split()[0], SEEDS, steps=STEPS)
    for mode in MODES:
        for seed in SEEDS:
            path = OUT / f"{mode}_{seed}.npz"
            if path.exists():
                continue
            torch.manual_seed(seed)
            model = build(mode)
            opt = torch.optim.AdamW(model.parameters(), lr=0.002)
            idx, pos = draws[seed]
            losses = []
            for step, ix in enumerate(idx, 1):
                opt.zero_grad()
                batch = [v[ix] for v in data]
                loss = branch_loss(forward(model, mode, batch), batch[-1], pos)
                loss.backward()
                opt.step()
                losses.append(loss.item())
                if step == 40 and mode != "change":
                    with np.load(PREVIOUS / path.name) as old:
                        np.testing.assert_allclose(
                            losses, old["loss"], atol=1e-6, rtol=1e-6
                        )
                if step in (40, 80, STEPS):
                    torch.save(model.state_dict(), OUT / f"{mode}_{seed}_{step}.pt")
                    print(mode, seed, step, np.mean(losses[-10:]), flush=True)
            assert np.isfinite(losses).all()
            np.savez(
                path, loss=losses, params=sum(p.numel() for p in model.parameters())
            )


if __name__ == "__main__":
    main()
