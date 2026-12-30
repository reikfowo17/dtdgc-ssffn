"""Score each checkpoint on fixed excerpts, and the final ones on complete CHB files."""

import argparse
import time
from pathlib import Path

import numpy as np
import torch

from full_dtdgc import validation
from fusion_pilot import excerpt
from joint_inference import SharedWavelets
from long_joint import MODES, OUT, SEEDS, STEPS, build, split
from own_continuous import FILES, features


def load_models(step):
    models = {}
    for mode in MODES:
        for seed in SEEDS:
            net = build(mode)
            net.load_state_dict(
                torch.load(
                    OUT / f"{mode}_{seed}_{step}.pt",
                    map_location="cpu",
                    weights_only=True,
                )
            )
            models[mode, seed] = net.eval()
            if mode == "ungated":
                assert (
                    not net.gate.weight.count_nonzero()
                    and not net.gate.bias.count_nonzero()
                )
    nets = [models["ungated", s].raw for s in SEEDS] + [
        models["running", s] for s in SEEDS
    ]
    return models, SharedWavelets(nets)


@torch.inference_mode()
def scores(models, shared, p, b, r, x):
    raw = shared(x)
    outputs = {}
    for k, seed in enumerate(SEEDS):
        dual = models["ungated", seed].dual.each(p, b, r)
        joint_raw = raw[k]
        outputs[f"joint_{seed}"] = (dual.sum(1) + joint_raw) / 3
        outputs[f"spectral_{seed}"] = dual.mean(1)
        outputs[f"raw_{seed}"] = joint_raw
        outputs[f"running_{seed}"] = raw[k + len(SEEDS)]
        for mode in ("tri", "dual", "change"):
            outputs[f"{mode}_{seed}"] = models[mode, seed](p, b, r)
        outputs[f"late_{seed}"] = (
            2 * outputs[f"dual_{seed}"] + outputs[f"running_{seed}"]
        ) / 3
    return outputs


def evaluate(models, shared, record, dest):
    p, b, r, x, y = record
    checks = torch.linspace(0, len(y) - 1, 3).long()
    shared.check(x[checks])
    rows = []
    begin = time.perf_counter()
    for j in range(0, len(y), 32):
        sl = slice(j, j + 32)
        rows.append(scores(models, shared, p[sl], b[sl], r[sl], x[sl]))
        if j and j % 1600 == 0:
            print(dest.stem, j, len(y), round(time.perf_counter() - begin), flush=True)
    data = {k: torch.cat([row[k] for row in rows]).numpy() for k in rows[0]}
    assert all(len(v) == len(y) and np.isfinite(v).all() for v in data.values())
    np.savez(dest, y=y.numpy(), **data)
    print(dest, round(time.perf_counter() - begin, 1), flush=True)


def continuous(i):
    p = next(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
    raw, target = excerpt(p, raw_256=True, continuous=True)
    power, back, rep, y = features(i)
    assert np.array_equal(y.numpy(), target)
    x = torch.from_numpy(raw)
    # In-place standardization to bound peak memory on multi-hour recordings.
    n = torch.arange(1, len(y) + 1)[:, None, None]
    mu = x.mean(-1, True).cumsum(0) / n
    ms = torch.cat([a.square().mean(-1, True) for a in x.split(64)]).cumsum(0) / n
    x.sub_(mu).div_((ms - mu.square()).clamp_min(0).sqrt().clamp_min(1))
    return power, back, rep, x, y


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--files", nargs="+", type=int, choices=FILES)
    args = parser.parse_args()
    if args.files:
        folder = OUT / "continuous"
        folder.mkdir(exist_ok=True)
        models, shared = load_models(STEPS)
        for i in args.files:
            dest = folder / f"chb{i:02}.npz"
            if not dest.exists():
                evaluate(models, shared, continuous(i), dest)
    else:
        for step in (40, 80, STEPS):
            folder = OUT / f"step{step}"
            folder.mkdir(exist_ok=True)
            models, shared = load_models(step)
            for p in split()[1]:
                dest = folder / (p.stem + ".npz")
                if not dest.exists():
                    power, back, rep, _, x, y = validation(p)
                    evaluate(models, shared, (power, back, rep, x, y), dest)


if __name__ == "__main__":
    main()
