import torch
from torch import nn
from torch.nn import functional as F

from ..montage import CHANNELS
from ..original.spectral_graph import BAND_FREQUENCIES, DTDGCN


class ConvEmbedding(nn.Module):
    def __init__(self, width, kernel=31, stride=4):
        super().__init__()
        self.filters = nn.Conv1d(1, width, kernel, stride=stride)
        self.mix = nn.Linear(width, width)

    def forward(self, x):
        batch, channels, samples = x.shape
        y = F.gelu(self.filters(x.reshape(batch * channels, 1, samples))).mean(dim=-1)
        return F.gelu(self.mix(y)).unflatten(0, (batch, channels))


class CompactDTDGCN(DTDGCN):
    def __init__(self, samples, width, features, cwt="legacy", readout="project", embed="linear", spectrum="linear",
                 graph="dual"):
        if readout not in ("project", "channel_conv"):
            raise ValueError(f"Unknown spectral readout: {readout}")
        if embed not in ("linear", "conv"):
            raise ValueError(f"Unknown node embedding: {embed}")
        self.readout, self.embed = readout, embed
        super().__init__(samples, width, features, cwt, spectrum, graph)

    def make_embedding(self, samples, width):
        return ConvEmbedding(width) if self.embed == "conv" else super().make_embedding(samples, width)

    def make_readout(self, width, features):
        if self.readout == "channel_conv":
            return nn.Conv1d(len(BAND_FREQUENCIES) * len(CHANNELS), features, 1)
        return super().make_readout(width, features)

    def read(self, nodes):
        return self.project(torch.cat(nodes, dim=1)) if self.readout == "channel_conv" else super().read(nodes)
