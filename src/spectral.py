import math

import torch
from torch import nn
from torch.nn import functional as F

from .topology import montage_masks, propagation_matrix

# Three representative frequencies per paper band, with 0.5 and 50 Hz included.
BAND_FREQUENCIES = ((0.5, 2, 3.5), (4.5, 6, 7.5), (8.5, 10, 11.5),
                    (14, 21, 28), (32, 41, 50))
BANDS_HZ = ((0.5, 4), (4, 8), (8, 12), (12, 30), (30, 50))


def total_scale_bands(total=150, fs=256, bands=BANDS_HZ):
    """Band-segmented frequencies of the common pywt 'totalscal' recipe (ASSUMPTION for the author's
    "wavelet scale is set to 150"): scales = 2*fc*total / arange(total, 1, -1), fc = 3 for cmor3-3,
    i.e. pseudo-frequencies fs*k/(2*total) for k = 2..total (1.71-128 Hz at 256 Hz, step 0.853 Hz).
    Scales inside each paper band are kept (band edges: [lo, hi), last band closed): 3/5/5/21/23."""
    frequencies = [fs * k / (2 * total) for k in range(2, total + 1)]
    groups = []
    for j, (lo, hi) in enumerate(bands):
        last = j == len(bands) - 1
        groups.append(tuple(f for f in frequencies if lo <= f and (f <= hi if last else f < hi)))
    if any(not g for g in groups):
        raise ValueError(f"A band has no scale for total={total}, fs={fs}")
    return tuple(groups)


CWT_CONFIGS = {
    "three": (BAND_FREQUENCIES, "mean"),  # v1-v5: 3 scales per band, mean magnitude
    "scales150": (total_scale_bands(), "fc"),  # v6: 57 in-band scales, one FC per band over scales
}


class MorletBank(nn.Module):
    """Finite-window cmor3-3 coefficients, differentiable through the input.

    Output (batch, 5 bands, channels, samples). reduce="mean" averages |coefficients| over the scales
    of a band; reduce="fc" compresses them with one Linear(scales -> 1) per band, initialised to the
    mean (author's reply: "after frequency band segmentation, a FC layer is used for scale compression").
    """

    def __init__(self, samples=256, fs=256, bands=BAND_FREQUENCIES, reduce="mean"):
        super().__init__()
        if reduce not in ("mean", "fc"):
            raise ValueError(f"Unknown scale reduction: {reduce}")
        tau = torch.arange(1 - samples, samples, dtype=torch.float32)
        frequencies = torch.tensor([f for band in bands for f in band], dtype=torch.float32)
        scale = (3 * fs / frequencies)[:, None]
        u = tau / scale
        kernel = torch.exp(-u.square() / 3 + 6j * torch.pi * u) / (math.sqrt(3 * math.pi) * scale.sqrt())
        # Linear convolution: FFT padding prevents opposite edges from wrapping.
        self.fft_size = 1 << (3 * samples - 3).bit_length()
        self.register_buffer("kernels", torch.fft.fft(kernel, n=self.fft_size))
        self.samples = samples
        self.sizes = [len(band) for band in bands]
        self.reduce = reduce
        if reduce == "fc":
            self.compress = nn.ModuleList(nn.Linear(n, 1) for n in self.sizes)
            for layer, n in zip(self.compress, self.sizes, strict=True):
                nn.init.constant_(layer.weight, 1 / n)
                nn.init.zeros_(layer.bias)

    def forward(self, x):
        spectrum = torch.fft.fft(x, n=self.fft_size)
        coefficients = torch.fft.ifft(spectrum[:, None] * self.kernels[None, :, None])
        coefficients = coefficients[..., self.samples - 1:2 * self.samples - 1].abs()
        if self.reduce == "mean" and len(set(self.sizes)) == 1:
            return coefficients.unflatten(1, (len(self.sizes), -1)).mean(dim=2)  # v1-v5 code path
        parts = coefficients.split(self.sizes, dim=1)
        if self.reduce == "mean":
            return torch.stack([p.mean(dim=1) for p in parts], dim=1)
        return torch.stack([fc(p.movedim(1, -1)).squeeze(-1) for fc, p in zip(self.compress, parts, strict=True)],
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
    def __init__(self, samples, width, features, cwt="three"):
        super().__init__()
        if cwt not in CWT_CONFIGS:
            raise ValueError(f"Unknown CWT configuration: {cwt}")
        bands, reduce = CWT_CONFIGS[cwt]
        self.cwt = MorletBank(samples, bands=bands, reduce=reduce)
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
