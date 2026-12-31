"""Replay the six-network B4 detector using the existing detector.pt checkpoint."""

import numpy as np
import torch

from b4_onset import recordings
from competitive_detector import CHECKPOINT, predictions
from competitive_report import DEST, SEEDS
from competitive_train import full
from rapid_study import focus, stream

MODELS = ("hard", "pool")
THRESHOLD = 0.04
FOCUS = 5.5


def replay(data, x, seeds=SEEDS):
    learned = np.mean(
        [np.mean([data[f"{k}_{s}"] for s in seeds], axis=0) for k in MODELS], axis=0
    )
    a = data["anomaly"]
    return (stream(learned, a, 7, 3, 0.5) <= THRESHOLD) | (focus(x, a) >= FOCUS)


def detect(power, background, weights):
    """Return one alarm flag per second, starting at recording onset."""
    selected = {f"{k}_{s}": weights[f"{k}_{s}"] for k in MODELS for s in SEEDS}
    return replay(*predictions(power, background, selected))


def verify():
    weights = torch.load(CHECKPOINT, map_location="cpu", weights_only=True)
    for _, _, path in recordings():
        p, b, _ = full(path)
        found = detect(p, b[..., 0], weights)
        with (
            np.load(DEST / (path.stem + ".npz")) as d,
            np.load(DEST / (path.stem + ".temporal.npz")) as aux,
        ):
            x = np.load(DEST / (path.stem + ".features.npy"))[:, :-1]
            expected = replay({**d, "anomaly": aux["anomaly"]}, x)
        np.testing.assert_array_equal(found, expected)
        print(path.stem, found.sum(), flush=True)


if __name__ == "__main__":
    verify()
