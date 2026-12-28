import torch
from torch import nn
from torch.nn import functional as F

from .lite.blocks import CausalMultiScaleContext, MeanContext
from .montage import CHANNELS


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
