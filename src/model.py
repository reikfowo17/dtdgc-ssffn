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


class MultiScaleMAGSCN(nn.Module):
    """V1 intra-window multi-scale temporal stem: parallel 20ms / 75ms / 200ms depthwise branches."""

    def __init__(self, channels, features, width):
        super().__init__()
        half = features // 2
        self.primary = nn.Conv1d(channels, half, 1)
        self.b_short = nn.Conv1d(half, half, 5, padding=2, groups=half)
        self.b_mid = nn.Conv1d(half, half, 19, padding=9, groups=half)
        self.b_long = nn.Conv1d(half, half, 51, padding=25, groups=half)
        self.fuse = nn.Sequential(
            nn.Conv1d(3 * half, half, 1, bias=False),
            nn.BatchNorm1d(half),
            nn.GELU(),
        )
        self.pool = nn.AdaptiveAvgPool1d(width)

    def forward(self, x):
        primary = F.gelu(self.primary(x))
        multi = torch.cat((self.b_short(primary), self.b_mid(primary), self.b_long(primary)), dim=1)
        ghost = self.fuse(multi) + primary
        shuffled = torch.stack((primary, ghost), dim=2).flatten(1, 2)
        length, width = shuffled.shape[-1], self.pool.output_size
        if length % width == 0:
            return F.avg_pool1d(shuffled, length // width)
        return self.pool(shuffled)


class CausalMultiScaleContext(nn.Module):
    """V1 inter-window strictly-causal multi-scale temporal head over consecutive 1s embeddings."""

    def __init__(self, in_channels, num_classes, drop=0.15):
        super().__init__()
        self.in_channels = in_channels
        self.proj = nn.Sequential(
            nn.Linear(2 * in_channels, in_channels),
            nn.LayerNorm(in_channels),
            nn.GELU(),
        )
        # Strictly causal temporal scales along seconds: 1s (k=1), 3s (k=3, d=1), 5s (k=3, d=2)
        self.conv_1s = nn.Conv1d(in_channels, in_channels, kernel_size=1)
        self.conv_3s = nn.Conv1d(in_channels, in_channels, kernel_size=3, dilation=1)
        self.conv_5s = nn.Conv1d(in_channels, in_channels, kernel_size=3, dilation=2)
        self.norm = nn.LayerNorm(in_channels)
        self.drop = nn.Dropout(drop)
        self.head = nn.Linear(in_channels, num_classes)

    def pool_1s(self, fused):
        """Pool (N, 2*features, width) -> (N, 2*features) preserving both mean and peak activity."""
        pooled = torch.cat((fused.mean(dim=-1), fused.amax(dim=-1)), dim=1)
        return self.proj(pooled)

    def _causal_block(self, seq_c_last):
        """seq_c_last: (B, L, D) -> causal multi-scale output (B, L, D) using only past/current steps."""
        x = seq_c_last.transpose(1, 2)  # (B, D, L)
        y1 = self.conv_1s(x)
        # Left-pad using replicate so boundary behavior matches clamped causal windows exactly
        y3 = self.conv_3s(F.pad(x, (2, 0), mode="replicate"))
        y5 = self.conv_5s(F.pad(x, (4, 0), mode="replicate"))
        y = self.drop(F.gelu(self.norm((y1 + y3 + y5).transpose(1, 2))))
        return seq_c_last + y

    def forward_last(self, seq_emb):
        """seq_emb: (B, L, D) -> logits (B, num_classes) for the last (current) second."""
        return self.head(self._causal_block(seq_emb)[:, -1])

    def forward_all(self, seq_emb):
        """seq_emb: (B, T, D) -> logits (B, T, num_classes) for every second in a contiguous stream."""
        return self.head(self._causal_block(seq_emb))


class SSFFN(nn.Module):
    def __init__(self, features, width, temporal="legacy"):
        super().__init__()
        if temporal not in ("legacy", "moderntcn", "multiscale"):
            raise ValueError(f"Unknown temporal block: {temporal}")
        self.modern = ModernTCNBlock(2, features) if temporal in ("moderntcn", "multiscale") else None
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
    def __init__(self, width=32, features=16, num_classes=2, cwt="legacy", temporal="legacy", context_s=1):
        super().__init__()
        if width < 1 or features < 2 or features % 2:
            raise ValueError("width must be positive and features must be positive and even")
        if context_s < 1:
            raise ValueError("context_s must be >= 1")
        channels = len(CHANNELS)
        self.context_s = context_s
        self.temporal_mode = temporal
        self.channel_gate = nn.Sequential(nn.Linear(channels, channels), nn.GELU(),
                                          nn.Linear(channels, channels), nn.Sigmoid())
        spatial_cls = MultiScaleMAGSCN if temporal == "multiscale" else MAGSCN
        self.spatial = spatial_cls(channels, features, width)
        self.spectral = DTDGCN(256, width, features, cwt)
        self.fusion = SSFFN(features, width, temporal)
        if temporal == "multiscale" and context_s > 1:
            self.context_head = CausalMultiScaleContext(2 * features, num_classes)
            self.classifier = None
        else:
            self.context_head = None
            self.classifier = nn.Linear(2 * features * width, num_classes)

    def _encode_1s_fused(self, x):
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        weighted = x * self.channel_gate(x.var(dim=-1, unbiased=False)).unsqueeze(-1)
        return self.fusion(self.spatial(weighted), self.spectral(weighted))

    def encode_1s(self, x):
        """Encode (N, 18, 256) 1s windows into (N, 2*features) embeddings for causal context modeling."""
        if self.context_head is None:
            raise RuntimeError("encode_1s is only used when context_head is enabled")
        return self.context_head.pool_1s(self._encode_1s_fused(x))

    def forward(self, x):
        if self.context_head is not None:
            if x.ndim == 3:
                x = x.unsqueeze(1)
            if x.ndim != 4 or x.shape[2:] != (len(CHANNELS), 256):
                raise ValueError("Expected (batch, context_s, 18, 256) EEG")
            b, l, c, t = x.shape
            emb = self.encode_1s(x.reshape(b * l, c, t)).reshape(b, l, -1)
            return self.context_head.forward_last(emb)
        fusion = self._encode_1s_fused(x)
        return self.classifier(fusion.flatten(1))
