import numpy as np
import torch
from scipy.fft import irfft, rfft
from scipy.signal import firwin, lfilter

from .bands import NCH, PAD, RATE, TAU, Bands

SLOW = 64
SPAN = 16
SIZES = (1, 2, 4)
REP = 4 * len(SIZES)
FLOOR = 1.
FIR = firwin(41, SLOW / RATE).astype(np.float32)


def running(v):
    v = v.astype(np.float64)
    out = np.empty(v.shape, np.float16)
    head = min(len(v), TAU)
    out[:head] = np.cumsum(v[:head], 0) / np.arange(1, head + 1).reshape(-1, *[1] * (v.ndim - 1))
    if len(v) > head:
        a = 1 / TAU
        out[head:] = lfilter([a], [1, a - 1], v[head:], axis=0, zi=(v[:head].mean(0) * (1 - a))[None])[0]
    return np.concatenate((out[:1], out[:-1]))


def background(power):
    p = (10 ** power.astype(np.float64) - 1e-6).mean(-1)
    return running(np.log10(np.maximum(p, 0) + 1e-2))


def matches(frames, sizes=SIZES):
    n = frames.shape[-1]
    frames = np.ascontiguousarray(frames, np.float32)
    whole = rfft(frames)
    one = np.cumsum(frames, -1, dtype=np.float64)
    two = np.cumsum(frames.astype(np.float64) ** 2, -1)
    out = []
    for size in sizes:
        k = size * SLOW
        t = np.zeros_like(frames)
        t[..., :k] = frames[..., n - k:] - frames[..., n - k:].mean(-1, keepdims=True)
        top = irfft(whole * np.conj(rfft(t)), n)[..., :n - 2 * k + 1]
        m, s = (np.concatenate((c[..., k - 1:k], c[..., k:n - k] - c[..., :n - 2 * k]), -1) for c in (one, two))
        var = np.maximum(s - m * m / k, 0) + k * FLOOR ** 2
        r = top / np.sqrt(var * ((t ** 2).sum(-1, keepdims=True) + k * FLOOR ** 2))
        thirds = [p.max(-1) for p in np.array_split(r, 3, axis=-1)]
        out += [np.max(thirds, 0), np.min(thirds, 0)]
    return out


def repetition(part, span=SPAN, sizes=SIZES):
    flat = lfilter(FIR, 1, part.transpose(1, 0, 2).reshape(NCH, -1), axis=-1)[:, ::RATE // SLOW]
    edge = np.diff(flat, axis=-1)[:, SLOW - 1:]
    got = []
    for v in (flat[:, SLOW:], edge):
        frames = np.lib.stride_tricks.sliding_window_view(v, span * SLOW, axis=-1)[:, ::SLOW]
        got += [np.stack(v) for v in zip(*(matches(ch, sizes) for ch in frames), strict=True)]
    return np.stack(got, -1).transpose(1, 0, 2)


def window(x, start, stop, left):
    part = np.asarray(x[max(start - left, 0):stop], np.float32)
    return np.concatenate((np.zeros((stop - start + left - len(part), NCH, RATE), np.float32), part))


def extract(x, chunk=120, *, power_only=False):
    bank = Bands('bands')
    power, rep = [], []
    for s in range(0, len(x), chunk):
        e = min(len(x), s + chunk)
        sig = torch.from_numpy(window(x, s, e, PAD)).permute(1, 0, 2).reshape(1, NCH, -1)
        with torch.inference_mode():
            power.append(torch.log10(bank(sig)[0].permute(2, 0, 1, 3) + 1e-6).numpy().astype(np.float16))
        if not power_only:
            rep.append(repetition(window(x, s, e, SPAN)).astype(np.float16))
    power = np.concatenate(power)
    if power_only:
        return power, background(power)
    return power, background(power), np.concatenate(rep)
