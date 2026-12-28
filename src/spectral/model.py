import torch
from torch import nn
from torch.nn import functional as F

from .bands import BANDS, NCH


class SpectralNet(nn.Module):
    def __init__(self, background=False, width=16, hidden=32, drop=.5):
        super().__init__()
        self.background, self.width = background, width
        per = BANDS * (4 if background else 2)
        self.norm = nn.BatchNorm1d(per)
        self.lift = nn.Linear(per, width)
        self.neck = nn.Sequential(nn.Dropout(drop), nn.Linear(NCH * width, hidden), nn.GELU())
        self.head = nn.Sequential(nn.Dropout(.2), nn.Linear(hidden, 1))
        self.register_buffer("scale", torch.tensor(1.))

    def forward(self, power, back=None):
        v = torch.log10(10 ** power / self.scale ** 2 + 1e-2)
        if self.background:
            base = torch.log10(10 ** back / self.scale ** 2 + 1e-2)
            v = torch.cat((v, v - base[..., None]), 2)
        h = F.gelu(self.lift(self.norm(v.flatten(2).flatten(0, 1)))).view(len(v), NCH, self.width)
        return self.head(self.neck(h.flatten(1)))[:, 0]
