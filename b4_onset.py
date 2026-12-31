"""Matched B4 fits with extra loss weight on observed seizure starts."""

import numpy as np
import torch

from b4_followup import FOLLOWUP
from background_continuous import OUT, SEEDS, files, inputs, predict
from background_study import fit, references
from baseline_study import batches, prepare, split
from fetch_background import ROOT

DEST = OUT / "onset"
OPTIONS = {"base": None, "5s_2x": (5, 2), "10s_2x": (10, 2), "10s_4x": (10, 4)}


def onset_mask(labels, width):
    masks = []
    for y in labels:
        # A positive first sample may be mid-seizure. Require a known transition.
        t = torch.arange(len(y))
        last = torch.where(y == 0, t, -1).cummax(0).values
        masks.append((last >= 0) & (y == 1) & (t - last <= width))
    return torch.cat(masks)


def weights(labels, width, factor):
    pos = torch.cat(labels).bool()
    w = 1 + (factor - 1) * onset_mask(labels, width).float()
    if pos.any():
        w[pos] /= w[pos].mean()
    return w


def recordings():
    yield from files()
    for i, name in FOLLOWUP.items():
        yield i, "event", ROOT / f"chb_mit_part2/chb{i}/{name}.edf"


def train():
    records = []
    for path in split()[0]:
        p, b, _, y = prepare(path)
        records.append((p, references(p, b, False), y))
    labels = [r[-1] for r in records]
    for seed in SEEDS:
        idx, _ = batches(labels, "random", 80, 16, seed)
        print(
            "onset samples",
            seed,
            *[onset_mask(labels, k)[idx].sum().item() for k in (5, 10)],
            flush=True,
        )
    nets = {}
    for name, option in OPTIONS.items():
        w = weights(labels, *option) if option else None
        for seed in SEEDS:
            nets[f"{name}_{seed}"] = fit(records, "B4", seed, weights=w)
    return nets


def run():
    DEST.mkdir(exist_ok=True, parents=True)
    nets = train()
    for i, kind, path in recordings():
        dest = DEST / (path.stem + ".npz")
        data = predict(nets, *inputs(i, kind, path))
        with np.load(OUT / dest.name) as old:
            np.testing.assert_array_equal(data["y"], old["y"])
            for seed in SEEDS:
                np.testing.assert_allclose(
                    data[f"base_{seed}"], old[f"B4_{seed}"], rtol=1e-6, atol=1e-6
                )
        np.savez(dest, **data)
        print(path.stem, flush=True)


if __name__ == "__main__":
    run()
