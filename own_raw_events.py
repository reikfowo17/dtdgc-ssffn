"""One-seed five-hour event check for the repository's compact DTDGC."""

import csv
from pathlib import Path

import numpy as np
import torch

from baseline_report import trailing
from baseline_study import MODELS, OUT, normalize
from continuous_pilot import BUDGETS
from fusion_pilot import excerpt
from own_continuous import DEST, FILES, calibrate, stream


@torch.inference_mode()
def infer(p, net, mode):
    x, y = excerpt(p, raw_256=True, continuous=True)
    x = torch.from_numpy(x)
    scores = []
    if mode == "running":
        n = torch.arange(1, len(x) + 1)[:, None, None]
        mu = x.mean(-1, True).cumsum(0) / n
        ms = (
            torch.cat([part.square().mean(-1, True) for part in x.split(64)]).cumsum(0)
            / n
        )
        sd = (ms - mu.square()).clamp_min(0).sqrt().clamp_min(1)
    for j, part in enumerate(x.split(16)):
        span = slice(j * 16, (j + 1) * 16)
        value = (
            (part - mu[span]) / sd[span]
            if mode == "running"
            else normalize(part, "window")
        )
        z = net(value)
        scores.append(z[:, 1] - z[:, 0])
    return torch.cat(scores).numpy(), y


def main():
    DEST.mkdir(parents=True, exist_ok=True)
    for mode in ("running", "window"):
        net = MODELS["dtdgc"]().eval()
        net.load_state_dict(
            torch.load(
                OUT / f"dtdgc_{mode}_7_0.002_80.pt",
                map_location="cpu",
                weights_only=True,
            )
        )
        values = {}
        for i in FILES:
            path = DEST / f"raw_{mode}_{i}.npz"
            if not path.exists():
                p = next(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
                z, y = infer(p, net, mode)
                assert np.isfinite(z).all()
                np.savez(path, z=z, y=y)
                print(mode, i, flush=True)
            with np.load(path) as d:
                values[i] = (d["z"], torch.from_numpy(d["y"]))
        evaluate(mode, values)


def evaluate(mode, values):
    with (DEST / f"{mode}_events.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "model",
                "span",
                "budget",
                "patient",
                "tail",
                "detected",
                "false_alarms",
                "hours",
                "latencies",
            ]
        )
        for width in (1, 4, 8, 16):
            cases = [
                stream(i + 100, trailing(z, width), y) for i, (z, y) in values.items()
            ]
            for budget, t in zip(BUDGETS, calibrate(cases[:2]), strict=True):
                for i, (c, s) in zip(FILES[2:], cases[2:], strict=True):
                    r = c.evaluate(s, t, latencies=True)
                    writer.writerow(
                        [
                            mode,
                            width,
                            budget,
                            i,
                            t,
                            r["detected"],
                            r["false_alarms"],
                            r["hours"],
                            r["latencies_s"],
                        ]
                    )


def fusion():
    """Compare the raw and dual model with their equal-branch fusion, seed 7."""
    with np.load(DEST / "dual_7_0.002_80.npz") as dual:
        for name in ("dual", "running+dual", "window+dual"):
            output = {}
            for i in FILES:
                path = (
                    DEST
                    / f"raw_{'window' if name.startswith('window') else 'running'}_{i}.npz"
                )
                with np.load(path) as raw:
                    y = torch.from_numpy(raw["y"])
                    z = dual[str(i)]
                    with np.load(DEST / f"chb{i:02}.npz") as features:
                        assert np.array_equal(features["arr_3"], raw["y"])
                    if name != "dual":
                        z = (2 * z + raw["z"]) / 3
                    output[i] = (z, y)
            evaluate(name, output)


if __name__ == "__main__":
    main()
    fusion()
