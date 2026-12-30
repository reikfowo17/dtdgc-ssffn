"""Run both saved seed-7 EEGNet and TCN normalizations on six continuous files."""

from pathlib import Path

import torch

from baseline_study import MODELS, normalize
from continuous_pilot import OUT, evaluate
from fusion_pilot import excerpt


@torch.inference_mode()
def main():
    OUT.mkdir(parents=True, exist_ok=True)
    models = {}
    for name in ("eegnet", "tcn"):
        for mode in ("window", "running"):
            net = MODELS[name]().eval()
            net.load_state_dict(
                torch.load(
                    f"results/baselines/{name}_{mode}_7_0.002_80.pt",
                    map_location="cpu",
                    weights_only=True,
                )
            )
            models[name, mode] = net
    for i in (7, 8, 10, 11, 13, 14):
        p = next(Path("data/pilot").glob(f"*/chb{i:02}/*.edf"))
        x, y = map(torch.from_numpy, excerpt(p, raw_256=True, continuous=True))
        for mode in ("window", "running"):
            for name in ("eegnet", "tcn"):
                tag = f"{name}_{mode}_7"
                if (OUT / f"{p.stem}_{tag}_probs.npz").exists():
                    continue
                net = models[name, mode]
                parts = []
                if mode == "running":
                    n = torch.arange(1, len(x) + 1)[:, None, None]
                    mu = x.mean(-1, True).cumsum(0) / n
                    ms = (
                        torch.cat(
                            [a.square().mean(-1, True) for a in x.split(128)]
                        ).cumsum(0)
                        / n
                    )
                    sd = (ms - mu.square()).clamp_min(0).sqrt().clamp_min(1)
                for j, a in enumerate(x.split(32)):
                    s = slice(j * 32, (j + 1) * 32)
                    v = (
                        normalize(a, "window")
                        if mode == "window"
                        else (a - mu[s]) / sd[s]
                    )
                    z = net(v)
                    parts.append(z[:, 1] - z[:, 0])
                evaluate(p, y, torch.cat(parts).numpy(), tag)
                print(p.stem, tag, flush=True)


if __name__ == "__main__":
    main()
