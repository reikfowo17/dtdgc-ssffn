from ..montage import CHANNELS
from ..original.model import DTDGC
from .blocks import CausalMultiScaleContext, MeanContext, MultiScaleMAGSCN, ResidualContext
from .spectral_graph import CompactDTDGCN


class DTDGCSSFFN(DTDGC):
    def __init__(self, width=32, features=16, num_classes=2, cwt="legacy", temporal="legacy", context_s=1,
                 stem=None, context=None, readout="project", embed="linear", context_norm="layer",
                 spectrum="linear", graph="dual"):
        if context_norm not in ("layer", "none") or (context_norm == "none" and context_s == 1):
            raise ValueError("context_norm is 'layer' or 'none', and 'none' needs a context head")
        if width < 1 or features < 2 or features % 2:
            raise ValueError("width must be positive and features must be positive and even")
        if context_s < 1:
            raise ValueError("context_s must be >= 1")
        stem = stem or ("multiscale" if temporal == "multiscale" else "single")
        context = context or ("causal" if temporal == "multiscale" and context_s > 1 else "none")
        if stem not in ("single", "multiscale") or context not in ("none", "causal", "mean", "residual"):
            raise ValueError(f"Unknown stem/context: {stem}/{context}")
        if (context == "none") != (context_s == 1):
            raise ValueError("context 'none' requires context_s == 1, and context_s > 1 needs a context head")
        self.context_s, self.context_norm = context_s, context_norm
        self.stem, self.context, self.readout, self.embed = stem, context, readout, embed
        super().__init__(width, features, num_classes, cwt, temporal, spectrum, graph)

    def make_spatial(self, channels, features, width):
        if self.stem == "multiscale":
            return MultiScaleMAGSCN(channels, features, width)
        return super().make_spatial(channels, features, width)

    def make_spectral(self, features, width, cwt):
        return CompactDTDGCN(256, width, features, cwt, self.readout, self.embed, self.spectrum, self.graph)

    def make_context(self, features, width, num_classes):
        if self.context == "none":
            return None
        if self.context == "causal":
            return CausalMultiScaleContext(2 * features, num_classes, norm=self.context_norm)
        if self.context == "residual":
            return ResidualContext(2 * features, num_classes, width, norm=self.context_norm)
        return MeanContext(2 * features, num_classes, self.context_s, norm=self.context_norm)

    def encode_1s(self, x):
        if self.context_head is None:
            raise RuntimeError("encode_1s is only used when context_head is enabled")
        return self.context_head.pool_1s(self.fuse(x))

    def forward(self, x):
        if self.context_head is None:
            return super().forward(x)
        if x.ndim == 3:
            x = x.unsqueeze(1)
        if x.ndim != 4 or x.shape[2:] != (len(CHANNELS), 256):
            raise ValueError("Expected (batch, context_s, 18, 256) EEG")
        b, l, c, t = x.shape
        return self.context_head.forward_last(self.encode_1s(x.reshape(b * l, c, t)).reshape(b, l, -1))
