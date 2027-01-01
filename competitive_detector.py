"""Export the selected detector and replay a single complete recording."""

import argparse

import numpy as np
import torch

from b4_onset import recordings
from background_study import references
from baseline_study import prepare, split
from competitive_report import DEST, SEEDS, alarm
from competitive_temporal import features
from competitive_train import Pooled, full, train
from competitive_verify import COMPONENTS, THRESHOLD, replay
from src.spectral.adaptive_background import AdaptiveBackground

CHECKPOINT = DEST / "detector.pt"


def export():
    paths = split()[0]
    records = [full(path) for path in paths[:6]]
    for path in paths[6:]:
        p, b, _, y = prepare(path)
        records.append((p, references(p, b, False), y))
    weights = fit_components(records)
    DEST.mkdir(exist_ok=True, parents=True)
    torch.save(weights, CHECKPOINT)


def fit_components(records):
    weights = {}
    for mode in COMPONENTS:
        for seed in SEEDS:
            weights[f"{mode}_{seed}"] = train(records, mode, seed).state_dict()
    return weights


@torch.inference_mode()
def predictions(power, background, weights):
    p, b = (torch.as_tensor(x, dtype=torch.float32) for x in (power, background))
    ref = references(p, b, False)
    x = features(p).numpy()
    data = {"anomaly": np.abs(x[:, :10]).max(1)}
    for key, state in weights.items():
        net = Pooled() if key.startswith("pool_") else AdaptiveBackground("B4")
        net.load_state_dict(state)
        net.eval()
        data[key] = torch.cat(
            [net(a, c) for a, c in zip(p.split(32), ref.split(32), strict=True)]
        ).numpy()
    return data, x


def detect(power, background, weights):
    """Return a Boolean per second. Pass one recording from its beginning.

    Inputs are the two arrays from spectral.features.extract(power_only=True).
    """
    data, _ = predictions(power, background, weights)
    return alarm(replay(data)["ensemble"], "original") <= THRESHOLD


def verify():
    weights = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    for _, _, path in recordings():
        p, b, _ = full(path)
        found = detect(p, b[..., 0], weights)
        with (
            np.load(DEST / (path.stem + ".npz")) as d,
            np.load(DEST / (path.stem + ".temporal.npz")) as aux,
        ):
            z = replay({**d, "anomaly": aux["anomaly"]})["ensemble"]
        np.testing.assert_array_equal(found, alarm(z, "original") <= THRESHOLD)
        print(path.stem, found.sum(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        export()
