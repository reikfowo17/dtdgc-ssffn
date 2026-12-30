import torch
from torch import nn
from torch.nn import functional as F

from .bands import BANDS, NCH
from .features import REP

SIZE = {'power': BANDS * 2, 'change': BANDS * 2, 'rep': REP}
TRI = (('power',), ('power', 'change'), ('power', 'rep'))


class Branch(nn.Module):
    def __init__(self, names, width=16, hidden=32):
        super().__init__()
        self.names = names
        size = sum(SIZE[n] for n in names)
        self.norm = nn.BatchNorm1d(size)
        self.lift = nn.Linear(size, width)
        self.neck = nn.Sequential(nn.Dropout(.5), nn.Linear(NCH * width, hidden), nn.GELU())
        self.head = nn.Sequential(nn.Dropout(.2), nn.Linear(hidden, 1))

    def encode(self, parts):
        v = torch.cat([parts[n] for n in self.names], 2)
        h = F.gelu(self.lift(self.norm(v.flatten(0, 1)))).view(len(v), -1)
        return self.neck(h)

    def forward(self, parts):
        return self.head(self.encode(parts))[:, 0]


class ThreeBranchNet(nn.Module):
    def __init__(self, branches=TRI, adaptive=False):
        super().__init__()
        self.branches = nn.ModuleList(Branch(n) for n in branches)
        self.register_buffer('scale', torch.tensor(1.))
        self.gate = None
        if adaptive:
            self.gate = nn.Linear(sum(b.head[1].in_features for b in self.branches), len(branches))
            nn.init.zeros_(self.gate.weight)
            nn.init.zeros_(self.gate.bias)

    def components(self, power, back, rep):
        v = torch.log10(10 ** power / self.scale ** 2 + 1e-2)
        base = torch.log10(10 ** back / self.scale ** 2 + 1e-2)[..., None]
        parts = {'power': v.flatten(2), 'change': (v - base).flatten(2), 'rep': rep}
        hidden = [b.encode(parts) for b in self.branches]
        z = torch.cat([b.head(h) for b, h in zip(self.branches, hidden)], 1)
        weights = None if self.gate is None else self.gate(torch.cat(hidden, 1)).softmax(1)
        return z, weights

    def each(self, power, back, rep):
        return self.components(power, back, rep)[0]

    def loss(self, power, back, rep, y, pos_weight=None):
        z, weights = self.components(power, back, rep)
        return branch_loss(z, y, pos_weight, weights)

    def forward(self, power, back, rep):
        return fuse(*self.components(power, back, rep))


def fuse(z, weights):
    return z.mean(1) if weights is None else (z * weights).sum(1)


def branch_loss(z, y, pos_weight=None, weights=None):
    loss = F.binary_cross_entropy_with_logits(fuse(z, weights), y, pos_weight=pos_weight)
    if z.shape[1] > 1:
        loss = loss + F.binary_cross_entropy_with_logits(z, y[:, None].expand_as(z), pos_weight=pos_weight)
    return loss
