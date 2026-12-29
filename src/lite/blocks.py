import torch
from torch import nn
from torch.nn import functional as F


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


class ResidualContext(CausalMultiScaleContext):
    def __init__(self, in_channels, num_classes, width, drop=0.15, norm="layer", head_drop=0.5):
        super().__init__(in_channels, num_classes, drop, norm)
        self.head = nn.Sequential(nn.Dropout(head_drop), self.head)
        self.direct = nn.Sequential(nn.Flatten(), nn.Dropout(head_drop), nn.Linear(in_channels * width, num_classes))

    def pool_1s(self, fused):
        return torch.cat((super().pool_1s(fused), self.direct(fused)), dim=1)

    def _split(self, seq_emb):
        return seq_emb[..., :self.in_channels], seq_emb[..., self.in_channels:]

    def forward_last(self, seq_emb):
        context, direct = self._split(seq_emb)
        return super().forward_last(context) + direct[:, -1]

    def forward_all(self, seq_emb):
        context, direct = self._split(seq_emb)
        return super().forward_all(context) + direct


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
