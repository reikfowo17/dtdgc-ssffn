import torch
from torch import nn
from torch.nn import functional as F

from .spectral import DTDGCN
from .topology import CHANNELS


class MAGSCN(nn.Module):
    def __init__(self, channels, features, width):
        super().__init__()
        half = features // 2
        self.primary = nn.Conv1d(channels, half, 1)
        self.depthwise = nn.Conv1d(half, half, 5, padding=2, groups=half)
        self.pointwise = nn.Conv1d(half, half, 1)
        self.pool = nn.AdaptiveAvgPool1d(width)

    def forward(self, x):
        primary = F.gelu(self.primary(x))
        ghost = F.gelu(self.pointwise(self.depthwise(primary)))
        shuffled = torch.stack((primary, ghost), dim=2).flatten(1, 2)
        length, width = shuffled.shape[-1], self.pool.output_size
        if length % width == 0:
            # Identical to adaptive pooling here, but its CUDA backward is deterministic.
            return F.avg_pool1d(shuffled, length // width)
        return self.pool(shuffled)


def _conv_bn(channels, kernel):
    return nn.Sequential(nn.Conv1d(channels, channels, kernel, padding=kernel // 2, groups=channels, bias=False),
                         nn.BatchNorm1d(channels))


class ModernTCNBlock(nn.Module):
    """Block of luodhhh/ModernTCN (ModernTCN-classification/models/ModernTCN.py), unmerged form:
    depthwise large+small kernel conv (each with BN) -> BN over D -> ConvFFN1 (groups=M) -> ConvFFN2
    (groups=D) -> residual. Input (B, M, D, N)."""

    def __init__(self, nvars, dmodel, large=51, small=5, ffn_ratio=2, drop=0.1):
        super().__init__()
        channels, dff = nvars * dmodel, dmodel * ffn_ratio
        self.large, self.small = _conv_bn(channels, large), _conv_bn(channels, small)
        self.norm = nn.BatchNorm1d(dmodel)
        self.ffn1 = nn.Sequential(nn.Conv1d(channels, nvars * dff, 1, groups=nvars), nn.Dropout(drop), nn.GELU(),
                                  nn.Conv1d(nvars * dff, channels, 1, groups=nvars), nn.Dropout(drop))
        self.ffn2 = nn.Sequential(nn.Conv1d(channels, nvars * dff, 1, groups=dmodel), nn.Dropout(drop), nn.GELU(),
                                  nn.Conv1d(nvars * dff, channels, 1, groups=dmodel), nn.Dropout(drop))

    def forward(self, x):
        b, m, d, n = x.shape
        y = x.reshape(b, m * d, n)
        y = self.large(y) + self.small(y)
        y = self.norm(y.reshape(b * m, d, n)).reshape(b, m * d, n)
        y = self.ffn1(y).reshape(b, m, d, n).transpose(1, 2).reshape(b, d * m, n)
        y = self.ffn2(y).reshape(b, d, m, n).transpose(1, 2)
        return x + y


class SSFFN(nn.Module):
    def __init__(self, features, width, temporal="legacy"):
        super().__init__()
        if temporal not in ("legacy", "moderntcn"):
            raise ValueError(f"Unknown temporal block: {temporal}")
        self.modern = ModernTCNBlock(2, features) if temporal == "moderntcn" else None
        self.q, self.k, self.v = (nn.Linear(width, width, bias=False) for _ in range(3))
        combined = 2 * features
        self.scale = features ** -0.5  # sqrt(d) in Eq. 15–16
        self.temporal = None if self.modern is not None else nn.Sequential(
            nn.Conv1d(combined, combined, 9, padding=4, groups=combined),
            nn.Conv1d(combined, combined, 1), nn.BatchNorm1d(combined),
            nn.Conv1d(combined, 2 * combined, 1, groups=combined), nn.GELU(),
            nn.Conv1d(2 * combined, combined, 1, groups=combined),
            nn.Conv1d(combined, 2 * combined, 1), nn.GELU(),
            nn.Conv1d(2 * combined, combined, 1),
        )
        self.ffn = nn.Sequential(nn.LayerNorm(width), nn.Linear(width, 2 * width),
                                 nn.GELU(), nn.Linear(2 * width, width))

    def forward(self, spatial, spectral):
        forward = (self.q(spatial) @ self.k(spectral).transpose(-1, -2) * self.scale).softmax(-1)
        reverse = (self.q(spectral) @ self.k(spatial).transpose(-1, -2) * self.scale).softmax(-1)
        attention = forward + reverse
        fused = torch.cat((attention @ self.v(spatial) + spatial,
                           attention @ self.v(spectral) + spectral), dim=1)
        if self.modern is not None:  # M = 2 variables (spatial, spectral), D = features, N = width
            b, c, n = fused.shape
            fused = self.modern(fused.reshape(b, 2, c // 2, n)).reshape(b, c, n)
        else:
            fused = fused + self.temporal(fused)
        return fused + self.ffn(fused)


class DTDGCSSFFN(nn.Module):
    def __init__(self, width=32, features=16, num_classes=2, cwt="legacy", temporal="legacy"):
        super().__init__()
        if width < 1 or features < 2 or features % 2:
            raise ValueError("width must be positive and features must be positive and even")
        channels = len(CHANNELS)
        self.channel_gate = nn.Sequential(nn.Linear(channels, channels), nn.GELU(),
                                          nn.Linear(channels, channels), nn.Sigmoid())
        self.spatial = MAGSCN(channels, features, width)
        self.spectral = DTDGCN(256, width, features, cwt)
        self.fusion = SSFFN(features, width, temporal)
        self.classifier = nn.Linear(2 * features * width, num_classes)

    def forward(self, x):
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        weighted = x * self.channel_gate(x.var(dim=-1, unbiased=False)).unsqueeze(-1)
        fusion = self.fusion(self.spatial(weighted), self.spectral(weighted))
        return self.classifier(fusion.flatten(1))
