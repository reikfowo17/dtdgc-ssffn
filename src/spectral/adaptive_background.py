"""Causal background ablations using the same classifier as the change branch."""

import numpy as np
import torch
from torch import nn

from .bands import BANDS, TAU
from .three_branch import Branch

# extra histories, separate directions, clipped background updates
CONFIG = {
    "B0": (False, False, False),
    "B1": (True, False, False),
    "B2": (False, True, False),
    "B3": (False, False, True),
    "B4": (True, True, False),
    "B5": (True, True, True),
}
WINDOWS = (30, 180, 600)


def prior_mean(x, width=None, robust=False):
    """Use only preceding seconds after the original first-sample initialization.

    With no width, match the original cumulative mean followed by EWMA.
    Limit each incoming log-power value to within 1 decade of the last estimate
    for the robust variant. The current classifier input is never clipped.
    """
    values = np.asarray(x, dtype=np.float64)
    out = np.empty_like(values)
    state = values[0].copy()
    if width:
        updates = np.empty_like(values)
    for t, value in enumerate(values):
        out[t] = state
        if robust:
            value = state + np.clip(value - state, -1.0, 1.0)
        if width:
            updates[t] = value
            if t >= width:
                state += (value - updates[t - width]) / width
                continue
        state += (value - state) / min(t + 1, TAU)
    return out


def references(power, original, robust):
    # Match spectral.features.background, including its half-precision cache.
    x = (10 ** power.numpy().astype(np.float64) - 1e-6).mean(-1)
    x = np.log10(np.maximum(x, 0) + 1e-2)

    def ref(width):
        return torch.from_numpy(prior_mean(x, width, robust).astype(np.float16)).float()

    return torch.stack(
        [ref(None) if robust else original, *(ref(w) for w in WINDOWS)], -1
    )


class AdaptiveBackground(Branch):
    def __init__(self, name):
        super().__init__(("power", "change"))
        multi, self.separate, _ = CONFIG[name]
        self.count = 1 + len(WINDOWS) if multi else 1
        size = 2 * BANDS * (1 + self.count * (2 if self.separate else 1))
        if size != self.norm.num_features:
            self.norm = nn.BatchNorm1d(size)
            self.lift = nn.Linear(size, 16)

    def forward(self, power, refs):
        v = torch.log10(10**power + 1e-2)
        bases = torch.log10(10 ** refs[..., : self.count] + 1e-2)
        delta = (v.unsqueeze(-2) - bases.unsqueeze(-1)).flatten(2)
        # Independent projection weights for increases and decreases, fused
        # before the shared GELU and channel classifier.
        if self.separate:
            delta = torch.cat((delta.relu(), (-delta).relu()), 2)
        return super().forward({"power": v.flatten(2), "change": delta})
