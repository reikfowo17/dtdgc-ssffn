"""Candidate alarm scores for the frozen two-column nested B4 predictions.

Call once per continuous scoring interval. The current second is available
at its end. Thresholds and rule selection belong to inner calibration only.
"""

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.special import expit

from src.benchmark.causal_norm import causal_z


def _mean(x, width):
    return uniform_filter1d(
        x.astype(float), width, mode="nearest", origin=(width - 1) // 2
    )


def _confirm(x):
    """Require two successive crossings with the original first-bin handling."""
    out = x.copy()
    out[1:] = np.minimum(x[1:], x[:-1])
    return out


def _background_penalty(joint):
    """Cap the correction at two logit units even in sustained activity.

    Use only earlier scores at least a minute old, and shrink the estimate
    toward zero for the first ten minutes of available background.
    """
    total = np.r_[0.0, np.cumsum(expit(joint), dtype=float)]
    end = np.maximum(0, np.arange(len(joint)) - 60)
    past = total[end] - total[np.maximum(0, end - 600)]
    return 2 * past / (past + 30)


def signals(pred):
    """Return one finite score per second for each fixed alarm rule.

    Input columns are tree and neural raw logits. Higher means stronger
    evidence. State is local to the current interval.
    """
    pred = np.asarray(pred)
    if pred.ndim != 2 or pred.shape[1] != 2 or not np.isfinite(pred).all():
        raise ValueError("Expected finite (T, 2) tree and neural logits")
    # Preserve the baseline float32 joint operation for ordinary logits.
    tree, neural = pred.T
    joint = 0.5 * tree + 0.5 * neural
    tree, neural = tree.astype(float), neural.astype(float)
    agree = joint - 0.25 * np.abs(tree - neural)
    # Smooth saturation limits the contribution of a single large spike.
    bounded = 4 * np.tanh(joint.astype(float) / 4)
    z = causal_z(joint, window_s=1200, guard_s=60, min_n=30, eps=1.25)
    fast = _confirm(_mean(joint, 4))
    medium = _confirm(_mean(joint, 6))
    return {
        "absolute_4": fast,
        "absolute_8": _confirm(_mean(joint, 8)),
        "persistence_4": 0.5 * (fast + _confirm(joint.astype(float))),
        "agreement_4": _confirm(_mean(agree, 4)),
        "agreement_8": _confirm(_mean(agree, 8)),
        "neural_6": _confirm(_mean(0.25 * tree + 0.75 * neural, 6)),
        "bounded_6": _confirm(_mean(bounded, 6)),
        "adaptive_6": _confirm(_mean(joint + 0.7 * z.clip(-5, 8), 6)),
        "background_6": medium - _background_penalty(joint),
    }
