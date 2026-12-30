"""Calibrate saved pilot SpectralNet models on CHB07/08, test four separate files."""

import csv
from pathlib import Path

import numpy as np
import torch

from continuous_pilot import BUDGETS, OUT, STATS, TAILS, choose, evaluate
from fusion_pilot import excerpt
from src.spectral.bands import PAD, Bands
from src.spectral.features import window
from src.spectral.model import SpectralNet


def power(p):
    cache = OUT / (p.stem + ".power.npz")
    if not cache.exists():
        x, y = excerpt(p, continuous=True)
        bank = Bands("bands")
        parts = []
        for i in range(0, len(y), 120):
            chunk = window(x, i, min(i + 120, len(y)), PAD)
            sig = torch.from_numpy(chunk).permute(1, 0, 2).reshape(1, 18, -1)
            parts.append(
                torch.log10(bank(sig)[0].permute(2, 0, 1, 3) + 1e-6).half().numpy()
            )
        np.savez(cache, x=np.concatenate(parts), y=y)
    with np.load(cache) as d:
        return torch.from_numpy(d["x"]).float(), torch.from_numpy(d["y"])


@torch.inference_mode()
def main():
    OUT.mkdir(exist_ok=True, parents=True)
    files = [
        next(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
        for i in (7, 8, 10, 11, 13, 14)
    ]
    for p in files:
        power(p)
        print(p.stem, flush=True)
    with (OUT / "spectral.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["mode", "seed", "patient", "budget", "tail", *STATS, "latencies"]
        )
        for mode in ("window", "balanced"):
            for seed in (7, 11, 23):
                net = SpectralNet().eval()
                net.load_state_dict(
                    torch.load(
                        f"results/baselines/spectral_{mode}_{seed}_0.002_80.pt",
                        map_location="cpu",
                        weights_only=True,
                    )
                )

                def score(p, net=net, mode=mode, seed=seed):
                    x, y = power(p)
                    z = torch.cat([net(part) for part in x.split(128)]).numpy()
                    return evaluate(p, y, z, f"spectral_{mode}_{seed}")

                val = [score(p) for p in files[:2]]
                grid = np.array(
                    [[[r[s] for s in STATS] for r in patient] for patient in val]
                ).sum(0)
                picks = [choose(grid, b)[0] for b in BUDGETS]
                for p in files[2:]:
                    rows = score(p)
                    for b, i in zip(BUDGETS, picks):
                        r = rows[i]
                        writer.writerow(
                            [
                                mode,
                                seed,
                                p.stem,
                                b,
                                TAILS[i],
                                *[r[s] for s in STATS],
                                r["latencies_s"],
                            ]
                        )
                print(mode, seed, picks, flush=True)


if __name__ == "__main__":
    main()
