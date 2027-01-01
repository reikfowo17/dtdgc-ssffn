"""Per-second causal, patient-specific evidence for an outer-subject classifier.

Every row describes EEG through the END of the corresponding one-second bin.
Call once per scored interval to reset state. The only labeled input is the
target's separate training prefix ending at the end of their first seizure.
"""
import numpy as np
from scipy.fft import rfft
from scipy.ndimage import minimum_filter1d, uniform_filter1d

from src.benchmark.causal_norm import causal_z

_SEEDS = (7, 11, 23)
_MODES = ("hard", "pool")
_KEYS = {f"{m}_{s}" for s in _SEEDS for m in _MODES}


def _mean(x, k):
    # Divide by available history in the first k-1 seconds.
    avg = uniform_filter1d(x, size=k, axis=0, origin=(k - 1)//2, mode="constant")
    n = min(k - 1, len(x))
    avg[:n] *= (k / np.arange(1, n+1)).reshape((n,) + (1,)*(x.ndim-1))
    return avg


def _top3(x):
    return np.partition(x, -3, axis=1)[:, -3:].mean(1)


def _z(x, floor):
    return causal_z(x, window_s=900, guard_s=45, eps=floor).astype("f")


def _power(p):
    return np.log10((10**np.asarray(p, dtype="f")).mean(-1) + .01)


def _template(power, refs, prefix):
    """Compare ongoing activity with phases of the first observed seizure.

    The power profile and shifts relative to the patient's own 600 s background
    each have their own scaling fitted exclusively from the labeled prefix.
    """
    pp, pb, labels = prefix
    pp = _power(pp)
    labels = np.asarray(labels, dtype=bool)
    if not labels.any() or labels.all() or np.any(labels[:-1] & ~labels[1:]):
        raise ValueError("Expected a background segment followed by the first seizure")
    out = {}
    for key, source, test in (
        ("profile", pp, power),
        ("shift", pp - np.asarray(pb)[..., -1], power - refs),
    ):
        base = source[~labels]
        mu = base.mean(0)
        sd = np.maximum(base.std(0), .25)
        event = np.clip((source[labels] - mu) / sd, -6, 6)
        # Variable-duration phase prototypes accommodate seizure evolution.
        parts = np.array_split(event, min(6, len(event)))
        centers = np.stack([a.mean(0).ravel() for a in parts])
        unit = centers / np.maximum(np.linalg.norm(centers, axis=1, keepdims=True), .5)
        current = _mean(np.clip((test - mu) / sd, -6, 6), 5).reshape(len(test), -1)
        # Fixed summation per row, independent of the length of the test trace.
        proj = np.einsum("ij,kj->ik", current, unit)
        match = proj.max(1)
        norm = np.linalg.norm(current, axis=1)
        out[key+"_cosine"] = match / np.maximum(norm, .5)
        out[key+"_projection_z"] = _z(match, 1.)
        out[key+"_distance"] = np.sqrt(np.maximum(0, (
            (current*current).mean(1, keepdims=True) + (centers*centers).mean(1)
            - 2*np.einsum("ij,kj->ik", current, centers)/current.shape[1]
        ).min(1)))
    return out


def _waveform(x):
    """Measure oscillatory concentration, channel synchrony and artifacts."""
    window = np.hanning(128).astype("f")
    rows = []
    for i in range(0, len(x), 512):
        v = x[i:i+512].astype("f", copy=False)
        v = v - v.mean(2, keepdims=True)
        scale = np.sqrt((v*v).mean(2) + .01)
        delta = np.abs(np.diff(v, axis=2))
        line = np.log10(.1 + delta.mean(2))
        norm = v / scale[..., None]
        # Mean absolute inter-channel correlation uses both signal polarities.
        corr = np.abs(norm @ norm.transpose(0,2,1)) / 128
        corr[:, np.arange(18), np.arange(18)] = 0
        spectrum = np.abs(rfft(v*window, axis=-1)[..., 2:31])**2
        spectrum /= spectrum.sum(2,keepdims=True) + 1
        peak = (spectrum[..., :-1] + spectrum[..., 1:]).max(2)
        shared = spectrum.mean(1)
        rows.append(np.column_stack((
            line.mean(1), _top3(line), np.log10(scale).mean(1),
            np.log10(scale).std(1), np.log10(.1 + delta.max((1,2))),
            (scale < 1).mean(1), np.abs(norm).max(2).mean(1),
            corr.mean((1,2)), _top3(corr.mean(2)),
            _top3(peak), (shared[:, :-1] + shared[:, 1:]).max(1),
        )).astype("f"))
    a = np.concatenate(rows)
    sm = _mean(a, 6)
    return {
        "line": sm[:,0], "line_z": _z(sm[:,0], .1),
        "focal_line_z": _z(sm[:,1], .1),
        "amplitude": sm[:,2], "amplitude_z": _z(sm[:,2], .1),
        "amplitude_spread": sm[:,3], "max_step": sm[:,4],
        "quiet_fraction": sm[:,5], "crest": sm[:,6],
        "synchrony": sm[:,7], "synchrony_z": _z(sm[:,7], .03),
        "focal_synchrony": sm[:,8], "focal_peak": sm[:,9],
        "shared_peak": sm[:,10], "shared_peak_z": _z(sm[:,10], .03),
    }


def _spectral(power, refs):
    """Broadband changes and persistent spatially localized band contrast."""
    shift = power - refs
    current = _mean(shift, 6)
    spatial = current.mean(1)
    relative = current - current.mean(2, keepdims=True)
    strongest = _top3(relative)
    broad = spatial.mean(1)
    # The channel means below are taken separately per frequency band.
    mean_z = np.stack([_z(v,.12) for v in spatial.T], 1)
    focal_z = np.stack([_z(v,.12) for v in strongest.T], 1)
    contrast = focal_z.max(1)
    anomaly = np.abs(mean_z).max(1)
    return {
        "broad_change": broad,
        "broad_z": _z(broad,.12),
        "focal_change": _top3(current).max(1),
        "narrow_contrast": strongest.max(1),
        "contrast_z": contrast,
        "contrast_persistence": _mean(contrast, 12),
        "gain_z": mean_z.max(1),
        "loss_z": -mean_z.min(1),
        "anomaly": anomaly, "anomaly_15": _mean(anomaly, 15),
        "shift_consistency": np.sqrt((current**2).mean((1,2))) /
            (.05 + _mean(np.sqrt((shift**2).mean((1,2))),6)),
        "slow_gain": spatial[:, :2].mean(1),
        "theta_gain": spatial[:, 2:4].mean(1),
        "alpha_gain": spatial[:, 4:6].mean(1),
        "beta_gain": spatial[:, 6:9].mean(1),
        "high_gain": spatial[:, 9],
        "fast_slow_ratio": power[:, :, 7:].mean((1,2)) - power[:, :, :4].mean((1,2)),
    }


def features(x, p, b, scores, prefix):
    """Compute deterministic, label-free test features for a complete interval.

    Pass six PS logits only, named hard_7, pool_7, etc. CP/FT logits would
    introduce other subjects into downstream training through their weights.
    """
    if set(scores) != _KEYS:
        raise ValueError("Expected exactly the hard and pool PS logits for three seeds")
    if len(x) == 0:
        raise ValueError("Empty interval")
    modes = [np.stack([scores[f"{mode}_{seed}"] for seed in _SEEDS]).astype("f")
             for mode in _MODES]
    hard, pool = (m.mean(0) for m in modes)
    avg = (hard + pool)*.5
    z = _z(avg, .5)
    result = {
        "hard": _mean(hard, 5), "pool": _mean(pool, 5),
        "ps": avg, "ps_z": z,
        "ps_z_5": _mean(z, 5), "ps_z_15": _mean(z, 15),
        "ps_z_30": _mean(z, 30),
        "ps_floor": minimum_filter1d(z, 6, origin=2, mode="nearest"),
        "ps_variability": np.sqrt(np.maximum(0, _mean(z*z,10) - _mean(z,10)**2)),
        "ps_disagreement": _mean(np.concatenate(modes).std(0), 6),
        "hard_z": _z(_mean(hard, 6),.5),
        "pool_z": _z(_mean(pool, 6),.5),
    }
    power, refs = _power(p), np.asarray(b)[..., -1]
    result.update(_template(power, refs, prefix))
    result.update(_waveform(x))
    result.update(_spectral(power, refs))
    return {k: np.ascontiguousarray(v, dtype=np.float32) for k, v in result.items()}
