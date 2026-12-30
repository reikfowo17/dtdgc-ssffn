"""Frozen continuous predictions for a new CHB-MIT cohort."""

import argparse
from pathlib import Path

import numpy as np
import torch

from branch_probe import history
from joint_inference import SharedWavelets
from long_joint import OUT, SEEDS, STEPS, build
from long_scores import continuous

CAL = (7, 8)
TEST = (15, 16, 17, 18)
RECORDINGS = dict(
    zip(
        CAL + TEST,
        ("chb07_12", "chb08_02", "chb15_06", "chb16_10", "chb17a_03", "chb18_29"),
        strict=True,
    )
)
ROOT = OUT / "fresh"


def load(mode, seed):
    path = OUT / f"{mode}_{seed}_{STEPS}.pt"
    if mode == "shuffle":
        path = OUT / "diagnostics" / f"shuffle_{seed}.pt"
        mode = "ungated"
    m = build(mode)
    m.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    return m.eval()


def anomaly(p):
    ref = history(p).numpy()
    v = np.log10((10 ** p.numpy()).mean(-1) + 0.01)
    return np.abs(((v - ref[..., 0]) / ref[..., 1]).mean(1)).max(1)


@torch.inference_mode()
def predict(i, models, shared):
    # continuous() and its feature cache key on patient ID alone.
    paths = list(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
    if len(paths) != 1 or paths[0].stem != RECORDINGS[i]:
        raise ValueError(f"Expected only {RECORDINGS[i]}.edf, found {paths}")
    p, b, r, x, y = continuous(i)
    shared.check(x[torch.linspace(0, len(y) - 1, 3).long()])
    data = {"y": y.numpy(), "anomaly": anomaly(p)}
    raw = []
    for j, chunk in enumerate(x.split(32)):
        raw.append(shared(chunk))
        if j % 50 == 0:
            print(i, j * 32, len(y), flush=True)
    raw = torch.cat(raw, 1)
    for k, seed in enumerate(SEEDS):
        for mode in ("tri", "change", "ungated", "shuffle"):
            net = models[mode, seed]
            branch = net.dual if mode in ("ungated", "shuffle") else net
            z = torch.cat(
                [
                    branch.each(*args)
                    for args in zip(p.split(32), b.split(32), r.split(32), strict=True)
                ]
            )
            if mode in ("ungated", "shuffle"):
                index = k + (len(SEEDS) if mode == "shuffle" else 0)
                if mode == "shuffle":
                    data[f"background_{seed}"] = z[:, 0].numpy()
                    data[f"spectral_{seed}"] = z.mean(1).numpy()
                z = torch.cat([z, raw[index, :, None]], 1)
            data[f"{mode}_{seed}"] = z.mean(1).numpy()
    assert all(a.shape == (len(y),) and np.isfinite(a).all() for a in data.values())
    if i in CAL:
        with np.load(OUT / "continuous" / f"chb{i:02}.npz") as old:
            for key in ("tri", "change", "ungated"):
                for s in SEEDS:
                    prev = "joint" if key == "ungated" else key
                    np.testing.assert_allclose(
                        data[f"{key}_{s}"], old[f"{prev}_{s}"], atol=5e-5, rtol=5e-5
                    )
    np.savez(ROOT / f"chb{i:02}.npz", **data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Download the four test files via Kaggle first",
    )
    parser.add_argument(
        "--files", type=int, nargs="+", choices=CAL + TEST, default=CAL + TEST
    )
    args = parser.parse_args()
    if args.fetch:
        from fetch_extra import KaggleApi, fetch

        api = KaggleApi()
        api.authenticate()
        for i in TEST:
            fetch(api, i)
    ROOT.mkdir(exist_ok=True, parents=True)
    models = {
        (m, s): load(m, s)
        for m in ("tri", "change", "ungated", "shuffle")
        for s in SEEDS
    }
    shared = SharedWavelets(
        [models[m, s].raw for m in ("ungated", "shuffle") for s in SEEDS]
    )
    for i in args.files:
        if not (ROOT / f"chb{i:02}.npz").exists():
            predict(i, models, shared)
