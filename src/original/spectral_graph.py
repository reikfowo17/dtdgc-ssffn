import math

import torch
from torch import nn
from torch.nn import functional as F

from ..montage import CHANNELS, montage_masks, propagation_matrix

BAND_FREQUENCIES = ((0.5, 2, 3.5), (4.5, 6, 7.5), (8.5, 10, 11.5),
                    (14, 21, 28), (32, 41, 50))


class MorletBank(nn.Module):
    def __init__(self, samples=256, fs=256):
        super().__init__()
        tau = torch.arange(1 - samples, samples, dtype=torch.float32)
        frequencies = torch.tensor(BAND_FREQUENCIES).flatten()
        scale = (3 * fs / frequencies)[:, None]
        u = tau / scale
        kernel = torch.exp(-u.square() / 3 + 6j * torch.pi * u) / (math.sqrt(3 * math.pi) * scale.sqrt())
        self.fft_size = 1 << (3 * samples - 3).bit_length()
        self.register_buffer("kernels", torch.fft.fft(kernel, n=self.fft_size))
        self.samples = samples

    def forward(self, x):
        spectrum = torch.fft.fft(x, n=self.fft_size)
        coefficients = torch.fft.ifft(spectrum[:, None] * self.kernels[None, :, None])
        coefficients = coefficients[..., self.samples - 1:2 * self.samples - 1]
        return coefficients.abs().unflatten(1, (5, -1)).mean(dim=2)


PAPER_BANDS = ((0.5, 4), (4, 8), (8, 12), (12, 30), (30, 50))
TOTAL_SCALES = 150
LOG_FLOOR = 1e-2


def scale_frequencies(total=TOTAL_SCALES, fs=256):
    return torch.arange(1, total + 1, dtype=torch.float64) * fs / (2 * total)


class ScaleBank(nn.Module):
    def __init__(self, samples=256, fs=256, total=TOTAL_SCALES, spectrum="linear"):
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
        self.log_norm = nn.BatchNorm2d(len(used), affine=False) if spectrum == "log" else None

    def forward(self, x):
        spectrum = torch.fft.fft(x, n=self.fft_size)
        coefficients = torch.fft.ifft(spectrum[:, None] * self.kernels[None, :, None])
        magnitude = coefficients[..., self.samples - 1:2 * self.samples - 1].abs()
        if self.log_norm is not None:
            magnitude = self.log_norm((magnitude + LOG_FLOOR).log())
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
    def __init__(self, samples, width, features, cwt="legacy", spectrum="linear", graph="dual"):
        super().__init__()
        if spectrum not in ("linear", "log") or (spectrum == "log" and cwt != "scales150"):
            raise ValueError("spectrum is 'linear' or 'log', and 'log' needs cwt 'scales150'")
        if cwt not in ("legacy", "scales150"):
            raise ValueError(f"Unknown CWT variant: {cwt}")
        if graph not in ("dual", "none"):
            raise ValueError(f"Unknown graph: {graph}")
        self.features, self.width = features, width
        self.cwt = MorletBank(samples) if cwt == "legacy" else ScaleBank(samples, spectrum=spectrum)
        self.embeddings = nn.ModuleList(self.make_embedding(samples, width) for _ in BAND_FREQUENCIES)
        self.graphs = nn.ModuleList(DualTopologyGraph(width) for _ in BAND_FREQUENCIES)
        self.project = self.make_readout(width, features)
        h, v = (propagation_matrix(m) if graph == "dual" else torch.eye(len(CHANNELS)) for m in montage_masks())
        self.register_buffer("horizontal", h)
        self.register_buffer("vertical", v)

    def make_embedding(self, samples, width):
        return nn.Sequential(nn.Linear(samples, width), nn.GELU(), nn.Linear(width, width), nn.GELU())

    def make_readout(self, width, features):
        return nn.Linear(5 * width, features * width)

    def read(self, nodes):
        pooled = torch.cat(nodes, dim=-1).mean(dim=1)
        return self.project(pooled).unflatten(-1, (self.features, self.width))

    def forward(self, x):
        bands = self.cwt(x).unbind(dim=1)
        return self.read([g(embed(band), self.horizontal, self.vertical)
                          for embed, g, band in zip(self.embeddings, self.graphs, bands, strict=True)])
