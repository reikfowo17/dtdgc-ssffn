import torch

from src.model import DTDGCSSFFN
from src.spectral import MorletBank
from src.topology import CHANNELS, montage_masks, propagation_matrix


def test_montage_keeps_horizontal_and_vertical_relations_distinct():
    h, v = montage_masks()
    idx = CHANNELS.index
    assert h[idx("F7-T7"), idx("F3-C3")] == 1
    assert v[idx("FP1-F7"), idx("F7-T7")] == 1
    assert v[idx("F7-T7"), idx("F3-C3")] == 0
    for a in [h, v]:
        assert torch.equal(a, a.T)
        assert (a.diag() == 0).all()
        assert torch.equal(propagation_matrix(a).diag(), torch.ones(18))


def test_morlet_distinguishes_alpha_from_beta():
    bank = MorletBank()
    t = torch.arange(256) / 256
    x = torch.sin(2 * torch.pi * torch.tensor([[10], [21]]) * t)[:, None, :]
    energy = bank(x)[:, :, 0, 64:192].mean(-1)
    assert energy.argmax(1).tolist() == [2, 3]


def test_binary_model_backpropagates_through_both_branches():
    torch.manual_seed(7)
    model = DTDGCSSFFN()
    pred = model(torch.randn(2, 18, 256))
    assert pred.shape == (2, 2)
    loss = torch.nn.functional.cross_entropy(pred, torch.tensor([0, 1]))
    loss.backward()
    for layer in (model.channel_gate[0], model.spatial.primary, model.spectral.graphs[0].horizontal):
        grad = layer.weight.grad
        assert grad is not None and torch.isfinite(grad).all() and grad.abs().sum() > 0


def test_magscn_fixed_pooling_matches_adaptive_pooling():
    torch.manual_seed(0)
    model = DTDGCSSFFN()
    x = torch.randn(3, 18, 256)
    branch = model.spatial
    primary = torch.nn.functional.gelu(branch.primary(x))
    ghost = torch.nn.functional.gelu(branch.pointwise(branch.depthwise(primary)))
    reference = branch.pool(torch.stack((primary, ghost), dim=2).flatten(1, 2))
    torch.testing.assert_close(branch(x), reference, rtol=0, atol=1e-6)
