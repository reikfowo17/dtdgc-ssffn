import math

import torch
from torch import nn
from torch.nn import functional as F

from .topology import montage_masks, propagation_matrix

# Three representative frequencies per paper band, with 0.5 and 50 Hz included.
BAND_FREQUENCIES = ((0.5, 2, 3.5), (4.5, 6, 7.5), (8.5, 10, 11.5),
                    (14, 21, 28), (32, 41, 50))


class MorletBank(nn.Module):
    """Finite-window cmor3-3 coefficients, differentiable through the input."""

    def __init__(self, samples=256, fs=256):
        super().__init__()
        tau = torch.arange(1 - samples, samples, dtype=torch.float32)
        frequencies = torch.tensor(BAND_FREQUENCIES).flatten()
        scale = (3 * fs / frequencies)[:, None]
        u = tau / scale
        kernel = torch.exp(-u.square() / 3 + 6j * torch.pi * u) / (math.sqrt(3 * math.pi) * scale.sqrt())
        # Linear convolution: FFT padding prevents opposite edges from wrapping.
        self.fft_size = 1 << (3 * samples - 3).bit_length()
        self.register_buffer("kernels", torch.fft.fft(kernel, n=self.fft_size))
        self.samples = samples

    def forward(self, x):
        spectrum = torch.fft.fft(x, n=self.fft_size)
        coefficients = torch.fft.ifft(spectrum[:, None] * self.kernels[None, :, None])
        coefficients = coefficients[..., self.samples - 1:2 * self.samples - 1]
        return coefficients.abs().unflatten(1, (5, -1)).mean(dim=2)


class DualTopologyGraph(nn.Module):
    def __init__(self, width):
        super().__init__()
        self.horizontal = nn.Linear(width, width, bias=False)
        self.vertical = nn.Linear(width, width, bias=False)
        self.merge = nn.Linear(2 * width, width)

    def forward(self, x, horizontal, vertical):
        h = F.gelu(self.horizontal(horizontal @ x))
        v = F.gelu(self.vertical(vertical @ x))
        return self.merge(torch.cat((h, v), dim=-1)) + x


class DTDGCN(nn.Module):
    def __init__(self, samples, width, features):
        super().__init__()
        self.cwt = MorletBank(samples)
        self.embeddings = nn.ModuleList(
            nn.Sequential(nn.Linear(samples, width), nn.GELU(), nn.Linear(width, width), nn.GELU())
            for _ in BAND_FREQUENCIES
        )
        self.graphs = nn.ModuleList(DualTopologyGraph(width) for _ in BAND_FREQUENCIES)
        self.project = nn.Linear(5 * width, features * width)
        self.features, self.width = features, width
        h, v = montage_masks()
        self.register_buffer("horizontal", propagation_matrix(h))
        self.register_buffer("vertical", propagation_matrix(v))

    def forward(self, x):
        bands = self.cwt(x).unbind(dim=1)
        aggregated = [g(embed(band), self.horizontal, self.vertical)
                      for embed, g, band in zip(self.embeddings, self.graphs, bands, strict=True)]
        pooled = torch.cat(aggregated, dim=-1).mean(dim=1)
        return self.project(pooled).unflatten(-1, (self.features, self.width))
