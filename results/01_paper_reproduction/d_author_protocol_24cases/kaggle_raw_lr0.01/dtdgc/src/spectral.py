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


PAPER_BANDS = ((0.5, 4), (4, 8), (8, 12), (12, 30), (30, 50))  # Ma et al., "DTDGCN" section
TOTAL_SCALES = 150  # Rui Ma (author reply): "The wavelet scale is set to 150"


def scale_frequencies(total=TOTAL_SCALES, fs=256):
    """Linear frequency grid of the common `totalscal` CWT recipe (scales = 2*fc*total / k):
    f_k = k * fs / (2 * total), k = 1..total, i.e. 0.85 Hz to the Nyquist frequency at 256 Hz.
    ASSUMPTION: the author confirmed only the number 150, not how the scales were spaced."""
    return torch.arange(1, total + 1, dtype=torch.float64) * fs / (2 * total)


class ScaleBank(nn.Module):
    """cmor3-3 CWT on 150 scales; within each paper band an FC layer compresses the scale axis."""

    def __init__(self, samples=256, fs=256, total=TOTAL_SCALES):
        super().__init__()
        frequencies = scale_frequencies(total, fs)
        groups = [((frequencies >= lo) & (frequencies < hi)).nonzero().flatten() for lo, hi in PAPER_BANDS]
        if any(not len(g) for g in groups):
            raise ValueError("Every band needs at least one CWT scale")
        used = torch.cat(groups)
        self.sizes = [len(g) for g in groups]
        tau = torch.arange(1 - samples, samples, dtype=torch.float32)
        scale = (3 * fs / frequencies[used].float())[:, None]
        u = tau / scale
        kernel = torch.exp(-u.square() / 3 + 6j * torch.pi * u) / (math.sqrt(3 * math.pi) * scale.sqrt())
        self.fft_size = 1 << (3 * samples - 3).bit_length()
        self.register_buffer("kernels", torch.fft.fft(kernel, n=self.fft_size))
        self.register_buffer("frequencies", frequencies[used].float())
        self.compress = nn.ModuleList(nn.Linear(n, 1) for n in self.sizes)
        self.samples = samples

    def forward(self, x):
        spectrum = torch.fft.fft(x, n=self.fft_size)
        coefficients = torch.fft.ifft(spectrum[:, None] * self.kernels[None, :, None])
        magnitude = coefficients[..., self.samples - 1:2 * self.samples - 1].abs()  # (B, scales, C, T)
        bands = magnitude.split(self.sizes, dim=1)
        return torch.stack([fc(b.movedim(1, -1)).squeeze(-1) for fc, b in zip(self.compress, bands, strict=True)],
                           dim=1)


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
    def __init__(self, samples, width, features, cwt="legacy"):
        super().__init__()
        if cwt not in ("legacy", "scales150"):
            raise ValueError(f"Unknown CWT variant: {cwt}")
        self.cwt = MorletBank(samples) if cwt == "legacy" else ScaleBank(samples)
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
