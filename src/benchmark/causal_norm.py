"""Strictly causal, unsupervised online normalizers for 1-second EEG logit streams.

Every output z[t] depends ONLY on unlabeled past inputs x[t'] with t' < t (and x[t] itself
as the value being centered/scaled). When `bounds` is provided, state resets independently
within each continuous (start, end) block.
"""

from __future__ import annotations

import numpy as np


def _apply_by_block(x: np.ndarray, bounds, fn) -> np.ndarray:
    arr = np.asarray(x, dtype=np.float64)
    if arr.ndim != 1:
        raise ValueError(f"Expected 1D stream, got shape {arr.shape}")
    if not np.isfinite(arr).all():
        raise ValueError("Input logit stream contains non-finite values")
    if bounds is None:
        return fn(arr)
    out = np.empty_like(arr)
    for a, b in bounds:
        out[a:b] = fn(arr[a:b])
    return out


def _causal_z_1d(x: np.ndarray, window_s: int, guard_s: int, min_n: int, eps: float) -> np.ndarray:
    n = len(x)
    out = np.zeros(n, dtype=np.float64)
    if n <= min_n:
        return out

    # Shift by x[0] for numerical stability on large constant offsets.
    xs = x - x[0]
    cs1 = np.empty(n + 1, dtype=np.float64)
    cs2 = np.empty(n + 1, dtype=np.float64)
    cs1[0] = 0.0
    cs2[0] = 0.0
    np.cumsum(xs, out=cs1[1:])
    np.cumsum(xs * xs, out=cs2[1:])

    idx = np.arange(min_n, n, dtype=np.int64)
    guarded = idx >= (guard_s + min_n)
    end = np.where(guarded, idx - guard_s, idx)
    start = np.where(guarded, np.maximum(0, end - window_s), 0)

    cnt = (end - start).astype(np.float64)
    mean_s = (cs1[end] - cs1[start]) / cnt
    mean_sq = (cs2[end] - cs2[start]) / cnt
    var = np.maximum(mean_sq - mean_s * mean_s, 0.0)
    scale = np.maximum(np.sqrt(var), eps)
    out[idx] = (xs[idx] - mean_s) / scale
    return out


def causal_z(
    x: np.ndarray,
    window_s: int = 1800,
    guard_s: int = 60,
    min_n: int = 30,
    eps: float = 0.5,
    bounds=None,
) -> np.ndarray:
    """Strictly causal rolling mean/std normalization using cumulative sums."""
    return _apply_by_block(x, bounds, lambda s: _causal_z_1d(s, window_s, guard_s, min_n, eps))


def _causal_robust_1d(
    x: np.ndarray, window_s: int, guard_s: int, step_s: int, min_n: int, eps: float
) -> np.ndarray:
    n = len(x)
    out = np.zeros(n, dtype=np.float64)
    if n <= min_n:
        return out

    for t_eval in range(min_n, n, step_s):
        if t_eval >= guard_s + min_n:
            end = t_eval - guard_s
            start = max(0, end - window_s)
        else:
            start, end = 0, t_eval
        w = x[start:end]
        med = float(np.median(w))
        mad = float(np.median(np.abs(w - med))) * 1.4826
        scale = max(mad, eps)
        hi = min(n, t_eval + step_s)
        out[t_eval:hi] = (x[t_eval:hi] - med) / scale
    return out


def causal_robust(
    x: np.ndarray,
    window_s: int = 1800,
    guard_s: int = 60,
    step_s: int = 5,
    min_n: int = 30,
    eps: float = 0.5,
    bounds=None,
) -> np.ndarray:
    """Strictly causal rolling median/MAD normalization on a forward-held stride.

    For every t in [t_eval, t_eval + step_s), the reference window ends strictly at
    <= t_eval <= t, guaranteeing zero look-ahead.
    """
    return _apply_by_block(x, bounds, lambda s: _causal_robust_1d(s, window_s, guard_s, step_s, min_n, eps))


def _causal_ewma_1d(
    x: np.ndarray, tau_s: float, clip_sigma: float, warmup_s: int, min_n: int, eps: float
) -> np.ndarray:
    n = len(x)
    out = np.zeros(n, dtype=np.float64)
    if n <= min_n:
        return out

    alpha = 1.0 / float(tau_s)
    one_m_alpha = 1.0 - alpha

    # Welford online stats during warmup (strictly past samples only).
    warm_end = min(n, warmup_s)
    count = 0
    mu = 0.0
    m2 = 0.0
    for t in range(warm_end):
        xt = float(x[t])
        if t >= min_n:
            std = float(np.sqrt(max(m2 / count, 0.0)))
            out[t] = (xt - mu) / max(std, eps)
        count += 1
        delta = xt - mu
        mu += delta / count
        m2 += delta * (xt - mu)

    if n <= warmup_s:
        return out

    # Robustly initialize EWMA state strictly from the past warmup prefix [0, warmup_s).
    prefix = x[:warmup_s]
    mu = float(np.median(prefix))
    mad = float(np.median(np.abs(prefix - mu))) * 1.4826
    var = max(mad, eps) ** 2

    for t in range(warmup_s, n):
        xt = float(x[t])
        scale = max(float(np.sqrt(max(var, 0.0))), eps)
        # Score BEFORE updating baseline so x[t] never leaks into its own normalizer.
        out[t] = (xt - mu) / scale
        lo = mu - clip_sigma * scale
        hi = mu + clip_sigma * scale
        xc = lo if xt < lo else (hi if xt > hi else xt)
        diff = xc - mu
        mu += alpha * diff
        var = one_m_alpha * (var + alpha * diff * diff)

    return out


def causal_ewma(
    x: np.ndarray,
    tau_s: float = 900.0,
    clip_sigma: float = 3.0,
    warmup_s: int = 300,
    min_n: int = 30,
    eps: float = 0.5,
    bounds=None,
) -> np.ndarray:
    """Strictly causal Winsorized online EWMA normalization (O(1) memory)."""
    return _apply_by_block(
        x, bounds, lambda s: _causal_ewma_1d(s, tau_s, clip_sigma, warmup_s, min_n, eps)
    )
