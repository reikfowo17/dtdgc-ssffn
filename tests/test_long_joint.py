import numpy as np
import torch
from scipy.special import expit

from joint_inference import SharedWavelets
from long_joint import build, forward
from long_report import prediction
from own_study import benchmark_dtdgc


def test_probability_pooling_extreme_scores():
    a = np.array([0.0, -2.0, 10.0, 1000.0, -1000.0])
    b = np.array([-1000.0, 0.0, 5.0, 1000.0, -1000.0])
    z = prediction({"spectral_7": a, "raw_7": b}, "probability_7")
    assert np.isfinite(z).all()
    np.testing.assert_allclose(expit(z), (2 * expit(a) + expit(b)) / 3)


def test_shared_wavelets_match_each_checkpoint():
    torch.manual_seed(31)
    models = [benchmark_dtdgc().eval() for _ in range(2)]
    with torch.no_grad():
        models[1].channel_gate[2].bias.uniform_(-3, 3)
        for layer in models[1].spectral.cwt.compress:
            layer.bias.uniform_(-0.5, 0.5)
    x = torch.randn(5, 18, 256)
    x[0] = 0
    x[1] *= 5
    SharedWavelets(models).check(x)


@torch.inference_mode()
def test_ungated_readouts_reproduce_joint():
    torch.manual_seed(17)
    model = build("ungated").eval()
    assert all(not p.requires_grad for p in model.gate.parameters())
    p, b, r, x = (
        torch.randn(3, 18, 10, 2),
        torch.randn(3, 18, 10),
        torch.randn(3, 18, 12),
        torch.randn(3, 18, 256),
    )
    logits = forward(model, "ungated", (p, b, r, None, x, None))
    dual = model.dual(p, b, r)
    raw = SharedWavelets([model.raw])(x)[0]
    torch.testing.assert_close(
        (dual * 2 + raw) / 3, logits.mean(1), atol=5e-5, rtol=5e-5
    )
