"""Share the fixed linear wavelet transform across full-size DTDGC checkpoints."""

import numpy as np
import torch
from scipy.fft import fft, ifft


class SharedWavelets:
    """Inference only, for the fixed 256-sample linear ScaleBank with positive channel gates."""

    def __init__(self, nets):
        self.nets = nets
        bank = nets[0].spectral.cwt
        assert bank.samples == 256 and bank.fft_size == 1024
        # The valid convolution uses indices 255..510. A 512 point FFT wraps
        # indices 512..765 only into 0..253, outside the retained interval.
        self.kernel = bank.kernels[:, ::2].contiguous().numpy()
        self.sizes = bank.sizes
        for net in nets:
            other = net.spectral.cwt
            assert not net.training and other.log_norm is None
            assert torch.equal(bank.kernels, other.kernels)
        self.weights = [
            torch.cat([net.spectral.cwt.compress[i].weight.detach() for net in nets])
            for i in range(5)
        ]
        self.bias = torch.stack(
            [
                torch.cat([layer.bias.detach() for layer in net.spectral.cwt.compress])
                for net in nets
            ]
        )

    def project(self, x):
        out = []
        # For a positive channel gate g, |CWT(g*x)| = g*|CWT(x)|.
        # Apply each network's g after the linear projection but before its bias.
        for slab in x.split(4):
            spectrum = fft(slab.numpy(), n=512, axis=-1)
            coeff = ifft(
                spectrum[:, None] * self.kernel[None, :, None],
                axis=-1,
                overwrite_x=True,
            )
            mag = torch.from_numpy(np.abs(coeff[..., 255:511]))
            out.append(
                torch.stack(
                    [
                        weight @ band.flatten(2)
                        for weight, band in zip(
                            self.weights, mag.split(self.sizes, 1), strict=True
                        )
                    ],
                    2,
                )
            )
        return torch.cat(out).view(len(x), len(self.nets), 5, 18, 256)

    @torch.inference_mode()
    def __call__(self, x):
        bands = self.project(x)
        variance = x.var(-1, unbiased=False)
        scores = []
        for i, net in enumerate(self.nets):
            g = net.channel_gate(variance).unsqueeze(-1)
            values = bands[:, i] * g[:, None] + self.bias[i, :, None, None]
            graph = net.spectral
            spectral = graph.read(
                [
                    layer(embed(v), graph.horizontal, graph.vertical)
                    for layer, embed, v in zip(
                        graph.graphs, graph.embeddings, values.unbind(1), strict=True
                    )
                ]
            )
            z = net.classifier(net.fusion(net.spatial(x * g), spectral).flatten(1))
            scores.append(z[:, 1] - z[:, 0])
        return torch.stack(scores)

    @torch.inference_mode()
    def check(self, x):
        actual = self(x)
        for net, z in zip(self.nets, actual, strict=True):
            logits = net(x)
            torch.testing.assert_close(
                z, logits[:, 1] - logits[:, 0], atol=5e-5, rtol=5e-5
            )


if __name__ == "__main__":
    import time

    from own_study import benchmark_dtdgc

    model = SharedWavelets([benchmark_dtdgc().eval() for _ in range(6)])
    x = torch.randn(32, 18, 256)
    model.check(x[:3])
    t = time.perf_counter()
    for _ in range(4):
        model(x)
    print("seconds per 1000", (time.perf_counter() - t) * 1000 / 128)
