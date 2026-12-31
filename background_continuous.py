"""Phase 2. Score full recordings with frozen B0/B1/B4 fits."""

from pathlib import Path

import numpy as np
import torch

from background_study import DEST, SEEDS, fit, references
from baseline_study import prepare, split
from fetch_background import NEW, ROOT, recordings
from fusion_pilot import excerpt
from own_continuous import features
from src.spectral.features import extract

OUT = DEST / "continuous"
MODELS = ("B0", "B1", "B4")
CAL = (7, 8)
REPLAY = (10, 11, 13, 14, 15, 16, 17, 18)


def files():
    for i in CAL + REPLAY:
        (path,) = Path("data/pilot").glob(f"*/chb{i:02}/*.edf")
        yield i, "event", path
    for i in NEW:
        (summary,) = ROOT.glob(f"*/chb{i:02}/*summary.txt")
        for kind, name in recordings(summary.read_text()).items():
            yield i, kind, summary.parent / name


def inputs(i, kind, path):
    if i in NEW:
        x, y = excerpt(path, continuous=True)
        p, b = extract(x, power_only=True)
        p, b, y = (torch.from_numpy(a).float() for a in (p, b, y))
    else:
        p, b, _, y = features(i)
    assert bool(y.any()) == (kind == "event")
    return p, references(p, b, False), y


def models():
    records = []
    train, _ = split()
    assert len(train) == 18
    for path in train:
        p, b, _, y = prepare(path)
        records.append((p, references(p, b, False), y))
    return {f"{m}_{s}": fit(records, m, s) for m in MODELS for s in SEEDS}


@torch.inference_mode()
def predict(nets, p, b, y):
    data = {"y": y.numpy()}
    for key, net in nets.items():
        data[key] = torch.cat(
            [net(a, c) for a, c in zip(p.split(32), b.split(32), strict=True)]
        ).numpy()
        assert np.isfinite(data[key]).all()
    return data


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True, parents=True)
    nets = models()
    for i, kind, path in files():
        dest = OUT / (path.stem + ".npz")
        if dest.exists():
            continue
        data = predict(nets, *inputs(i, kind, path))
        print(path.stem, kind, len(data["y"]), data["y"].sum(), flush=True)
        np.savez(dest, **data)
