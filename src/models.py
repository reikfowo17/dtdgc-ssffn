import torch
from torch import nn
from torch.nn import functional as F

from .spectral_graph import DTDGCN
from .montage import CHANNELS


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
            return F.avg_pool1d(shuffled, length // width)
        return self.pool(shuffled)


def _conv_bn(channels, kernel):
    return nn.Sequential(nn.Conv1d(channels, channels, kernel, padding=kernel // 2, groups=channels, bias=False),
                         nn.BatchNorm1d(channels))


class ModernTCNBlock(nn.Module):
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
    def __init__(self, in_channels, num_classes, drop=0.15, norm="layer"):
        super().__init__()
        self.in_channels = in_channels
        self.proj = nn.Sequential(
            nn.Linear(2 * in_channels, in_channels),
            nn.LayerNorm(in_channels) if norm == "layer" else nn.Identity(),
            nn.GELU(),
        )
        self.conv_1s = nn.Conv1d(in_channels, in_channels, kernel_size=1)
        self.conv_3s = nn.Conv1d(in_channels, in_channels, kernel_size=3, dilation=1)
        self.conv_5s = nn.Conv1d(in_channels, in_channels, kernel_size=3, dilation=2)
        self.norm = nn.LayerNorm(in_channels) if norm == "layer" else nn.Identity()
        self.drop = nn.Dropout(drop)
        self.head = nn.Linear(in_channels, num_classes)

    def pool_1s(self, fused):
        pooled = torch.cat((fused.mean(dim=-1), fused.amax(dim=-1)), dim=1)
        return self.proj(pooled)

    def _causal_block(self, seq_c_last):
        x = seq_c_last.transpose(1, 2)
        y1 = self.conv_1s(x)
        y3 = self.conv_3s(F.pad(x, (2, 0), mode="replicate"))
        y5 = self.conv_5s(F.pad(x, (4, 0), mode="replicate"))
        y = self.drop(F.gelu(self.norm((y1 + y3 + y5).transpose(1, 2))))
        return seq_c_last + y

    def forward_last(self, seq_emb):
        return self.head(self._causal_block(seq_emb)[:, -1])

    def forward_all(self, seq_emb):
        return self.head(self._causal_block(seq_emb))


class MeanContext(CausalMultiScaleContext):
    def __init__(self, in_channels, num_classes, context_s, drop=0.15, norm="layer"):
        super().__init__(in_channels, num_classes, drop, norm)
        del self.conv_1s, self.conv_3s, self.conv_5s, self.norm
        self.context_s = context_s

    def forward_last(self, seq_emb):
        return self.head(self.drop(seq_emb.mean(dim=1)))

    def forward_all(self, seq_emb):
        x = seq_emb.transpose(1, 2)
        x = F.pad(x, (self.context_s - 1, 0), mode="replicate")
        mean = F.avg_pool1d(x, self.context_s, stride=1).transpose(1, 2)
        return self.head(self.drop(mean))


class EEGNet(nn.Module):
    def __init__(self, channels=18, num_classes=2, f1=8, d=2, f2=16, kernel=64, drop=0.25, context_s=1,
                 context=None):
        super().__init__()
        context = context or "none"
        if context not in ("none", "causal", "mean"):
            raise ValueError(f"Unknown context: {context}")
        if context_s < 1 or (context == "none") != (context_s == 1):
            raise ValueError("context 'none' requires context_s == 1, and context_s > 1 needs a context head")
        self.context_s, self.context, self.maps = context_s, context, f2
        self.net = nn.Sequential(
            nn.Conv2d(1, f1, (1, kernel), padding=(0, kernel // 2), bias=False), nn.BatchNorm2d(f1),
            nn.Conv2d(f1, f1 * d, (channels, 1), groups=f1, bias=False), nn.BatchNorm2d(f1 * d), nn.ELU(),
            nn.AvgPool2d((1, 4)), nn.Dropout(drop),
            nn.Conv2d(f1 * d, f1 * d, (1, 16), padding=(0, 8), groups=f1 * d, bias=False),
            nn.Conv2d(f1 * d, f2, 1, bias=False), nn.BatchNorm2d(f2), nn.ELU(),
            nn.AvgPool2d((1, 8)), nn.Dropout(drop), nn.Flatten())
        with torch.no_grad():
            n = self.net(torch.zeros(1, 1, channels, 256)).shape[1]
        if context == "none":
            self.context_head = None
            self.head = nn.Linear(n, num_classes)
        else:
            self.context_head = (CausalMultiScaleContext(f2, num_classes) if context == "causal"
                                 else MeanContext(f2, num_classes, context_s))
            self.head = None

    def encode_1s(self, x):
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        return self.context_head.pool_1s(self.net(x.unsqueeze(1)).unflatten(1, (self.maps, -1)))

    def forward(self, x):
        if self.context_head is not None:
            if x.ndim != 4 or x.shape[2:] != (len(CHANNELS), 256):
                raise ValueError("Expected (batch, context_s, 18, 256) EEG")
            return self.context_head.forward_last(self.encode_1s(x.flatten(0, 1)).unflatten(0, x.shape[:2]))
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        return self.head(self.net(x.unsqueeze(1)))


def _deep_block(cin, cout, kernel, drop):
    return [nn.Dropout(drop), nn.Conv2d(cin, cout, (1, kernel), padding=(0, kernel // 2 - 1), bias=False),
            nn.BatchNorm2d(cout), nn.ELU(), nn.MaxPool2d((1, 3), stride=(1, 3))]


class DeepConvNet(nn.Module):
    def __init__(self, channels=18, num_classes=2, filters=(25, 50, 100, 200), kernel=10, drop=0.5):
        super().__init__()
        self.context_head = None
        first = filters[0]
        layers = [nn.Conv2d(1, first, (1, kernel), padding=(0, kernel // 2 - 1)),
                  nn.Conv2d(first, first, (channels, 1), bias=False), nn.BatchNorm2d(first), nn.ELU(),
                  nn.MaxPool2d((1, 3), stride=(1, 3))]
        for cin, cout in zip(filters[:-1], filters[1:]):
            layers += _deep_block(cin, cout, kernel, drop)
        self.net = nn.Sequential(*layers, nn.Flatten())
        with torch.no_grad():
            n = self.net(torch.zeros(1, 1, channels, 256)).shape[1]
        self.head = nn.Linear(n, num_classes)

    def forward(self, x):
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        return self.head(self.net(x.unsqueeze(1)))


class _TemporalBlock(nn.Module):
    def __init__(self, cin, cout, kernel, dilation, drop):
        super().__init__()
        self.pad = (kernel - 1) * dilation
        self.conv1 = nn.Conv1d(cin, cout, kernel, dilation=dilation)
        self.conv2 = nn.Conv1d(cout, cout, kernel, dilation=dilation)
        self.drop = nn.Dropout(drop)
        self.down = nn.Conv1d(cin, cout, 1) if cin != cout else nn.Identity()

    def forward(self, x):
        y = self.drop(F.relu(self.conv1(F.pad(x, (self.pad, 0)))))
        y = self.drop(F.relu(self.conv2(F.pad(y, (self.pad, 0)))))
        return F.relu(y + self.down(x))


class TCN(nn.Module):
    def __init__(self, channels=18, num_classes=2, hidden=64, levels=4, kernel=5, drop=0.2):
        super().__init__()
        self.context_head = None
        self.blocks = nn.Sequential(*(_TemporalBlock(channels if i == 0 else hidden, hidden, kernel, 2 ** i, drop)
                                      for i in range(levels)))
        self.head = nn.Linear(hidden, num_classes)

    def forward(self, x):
        if x.ndim != 3 or x.shape[1:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, 18, 256) EEG")
        return self.head(self.blocks(x).mean(dim=-1))


BASELINES = {"eegnet": EEGNet, "deepconvnet": DeepConvNet, "tcn": TCN}


class SSFFN(nn.Module):
    def __init__(self, features, width, temporal="legacy"):
        super().__init__()
        if temporal not in ("legacy", "moderntcn", "multiscale"):
            raise ValueError(f"Unknown temporal block: {temporal}")
        self.modern = ModernTCNBlock(2, features) if temporal in ("moderntcn", "multiscale") else None
        self.q, self.k, self.v = (nn.Linear(width, width, bias=False) for _ in range(3))
        combined = 2 * features
        self.scale = features ** -0.5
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
        if self.modern is not None:
            b, c, n = fused.shape
            fused = self.modern(fused.reshape(b, 2, c // 2, n)).reshape(b, c, n)
        else:
            fused = fused + self.temporal(fused)
        return fused + self.ffn(fused)


class DTDGCSSFFN(nn.Module):
    def __init__(self, width=32, features=16, num_classes=2, cwt="legacy", temporal="legacy", context_s=1,
                 stem=None, context=None, readout="project", embed="linear", context_norm="layer",
                 spectrum="linear"):
        super().__init__()
        if context_norm not in ("layer", "none") or (context_norm == "none" and context_s == 1):
            raise ValueError("context_norm is 'layer' or 'none', and 'none' needs a context head")
        if width < 1 or features < 2 or features % 2:
            raise ValueError("width must be positive and features must be positive and even")
        if context_s < 1:
            raise ValueError("context_s must be >= 1")
        stem = stem or ("multiscale" if temporal == "multiscale" else "single")
        context = context or ("causal" if temporal == "multiscale" and context_s > 1 else "none")
        if stem not in ("single", "multiscale") or context not in ("none", "causal", "mean"):
            raise ValueError(f"Unknown stem/context: {stem}/{context}")
        if (context == "none") != (context_s == 1):
            raise ValueError("context 'none' requires context_s == 1, and context_s > 1 needs a context head")
        channels = len(CHANNELS)
        self.context_s = context_s
        self.temporal_mode = temporal
        self.stem, self.context, self.readout, self.embed = stem, context, readout, embed
        self.context_norm, self.spectrum = context_norm, spectrum
        self.channel_gate = nn.Sequential(nn.Linear(channels, channels), nn.GELU(),
                                          nn.Linear(channels, channels), nn.Sigmoid())
        spatial_cls = MultiScaleMAGSCN if stem == "multiscale" else MAGSCN
        self.spatial = spatial_cls(channels, features, width)
        self.spectral = DTDGCN(256, width, features, cwt, readout=readout, embed=embed, spectrum=spectrum)
        self.fusion = SSFFN(features, width, temporal)
        if context != "none":
            self.context_head = (CausalMultiScaleContext(2 * features, num_classes, norm=context_norm)
                                 if context == "causal"
                                 else MeanContext(2 * features, num_classes, context_s, norm=context_norm))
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
