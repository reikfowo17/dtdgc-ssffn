import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from ..montage import CHANNELS

RATE = 128
PAD = 2
NCH = 18
EDGES = (0.5, 2, 4, 6, 8, 10, 13, 17, 23, 30, 45)
BANDS = len(EDGES) - 1
TAU = 900


def mirror_index():
    swap = str.maketrans('12345678', '21436587')
    names = [frozenset(c.split('-')) for c in CHANNELS]
    return [names.index(frozenset(c.translate(swap).split('-'))) for c in CHANNELS]


class Bands(nn.Module):
    def __init__(self, kind):
        super().__init__()
        self.kind = kind
        self.size = 256 if kind == 'bands' else 128
        freq = np.fft.rfftfreq(self.size, 1 / RATE)
        if kind == 'cwt':
            f = np.geomspace(1, 45, 30)
            t = (np.arange(RATE) - RATE / 2) / RATE
            s = 3 / f[:, None]
            k = np.exp(-(t / s) ** 2 / 3) * np.exp(2j * np.pi * 3 * t / s) / np.sqrt(s * np.pi * 3)
            self.register_buffer('kernel', torch.tensor(np.concatenate((k.real, k.imag)) / RATE, dtype=torch.float32)[:, None])
            self.count = 30
        else:
            m = np.stack([(freq >= a) & (freq < b) for a, b in zip(EDGES[:-1], EDGES[1:], strict=True)]).astype(np.float32)
            self.register_buffer('mask', torch.tensor(m / np.maximum(m.sum(1, keepdims=True), 1)))
            self.register_buffer('win', torch.hann_window(self.size))
            self.count = BANDS

    def forward(self, x):
        b, c, n = x.shape
        secs = n // RATE - PAD
        if self.kind == 'cwt':
            y = F.conv1d(x.reshape(b * c, 1, n), self.kernel, stride=16)
            y = (y[:, :30] ** 2 + y[:, 30:] ** 2 + 1e-6).sqrt()
            y = y[..., -8 * secs:].reshape(b, c, 30, secs, 2, 4).mean(-1)
            return y ** 2
        frames = x.unfold(-1, self.size, RATE // 2)[..., -2 * secs:, :]
        p = torch.fft.rfft(frames * self.win, dim=-1).abs() ** 2 / self.size
        p = p @ self.mask.T
        return p.reshape(b, c, secs, 2, -1).permute(0, 1, 4, 2, 3)
