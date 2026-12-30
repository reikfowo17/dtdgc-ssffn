import torch

from own_study import Joint, model_for, onset_weights, train
from src.spectral.three_branch import branch_loss


def test_onset_weights_respect_patient_and_event_boundaries():
    a = torch.tensor([0.0] + [1.0] * 14)
    b = torch.tensor([1.0] * 12 + [0.0, 1.0])
    w = onset_weights([a, b])
    y = torch.cat([a, b])
    assert w[15] == w[1] == w[-1]
    assert w[1] == 2 * w[11]
    assert torch.all(w[y == 0] == 1)
    torch.testing.assert_close(w[y == 1].sum(), y.sum())


def test_fusion_initially_preserves_each_component_and_receives_gradients():
    model = Joint().eval()
    p, b, r, x = (
        torch.randn(3, 18, 10, 2),
        torch.randn(3, 18, 10),
        torch.randn(3, 18, 12),
        torch.randn(3, 18, 256),
    )
    z = model(p, b, r, x)
    torch.testing.assert_close(z[:, :2], model.dual.each(p, b, r))
    raw = model.raw(x)
    torch.testing.assert_close(z[:, 2], raw[:, 1] - raw[:, 0])
    branch_loss(z, torch.tensor([0.0, 1.0, 0.0])).backward()
    for param in (
        model.raw.classifier.weight,
        model.gate.weight,
        model.dual.branches[1].lift.weight,
    ):
        assert param.grad.isfinite().all() and param.grad.abs().sum() > 0


def test_tri_training_checkpoint_prefix():
    samples = [
        (
            torch.randn(10, 18, 10, 2),
            torch.randn(10, 18, 10),
            torch.randn(10, 18, 12),
            torch.arange(10).float() % 2,
        )
        for _ in range(2)
    ]
    a = next(train(samples, "tri", 7, [2]))[1]
    b = next(train(samples, "tri", 7, [2, 4]))[1]
    for x, y in zip(a.parameters(), b.parameters(), strict=True):
        torch.testing.assert_close(x, y)
    assert len(model_for("dual").branches) == 2


def test_full_model_ungated_control_matches_frozen_identity():
    torch.manual_seed(7)
    net = Joint(full=True)
    assert sum(p.numel() for p in net.raw.parameters()) == 1414821
    assert sum(p.numel() for p in net.parameters()) == 1441991
    net.gate.requires_grad_(False)
    opt = torch.optim.AdamW(net.parameters(), lr=0.002)
    inputs = (
        torch.randn(2, 18, 10, 2),
        torch.randn(2, 18, 10),
        torch.randn(2, 18, 12),
        torch.randn(2, 18, 256),
    )
    branch_loss(net(*inputs), torch.tensor([1.0, 0.0])).backward()
    opt.step()
    assert net.gate.weight.count_nonzero() == 0 and net.gate.bias.count_nonzero() == 0
    net.eval()
    with torch.no_grad():
        raw = net.raw(inputs[-1])
        torch.testing.assert_close(net(*inputs)[:, 2], raw[:, 1] - raw[:, 0])
