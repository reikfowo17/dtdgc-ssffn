import torch
from src.spectral.three_branch import ThreeBranchNet, branch_loss, BANDS, NCH, REP


def test_gate_initialization_and_learning():
    torch.manual_seed(7)
    baseline = ThreeBranchNet().eval()
    model = ThreeBranchNet(adaptive=True).eval()
    model.branches.load_state_dict(baseline.branches.state_dict())
    x = (torch.randn(8, NCH, BANDS, 2), torch.randn(8, NCH, BANDS),
         torch.rand(8, NCH, REP))
    y = torch.arange(8).float() % 2
    torch.testing.assert_close(model(*x), baseline(*x))
    loss = model.loss(*x, y)
    torch.testing.assert_close(loss, branch_loss(baseline.each(*x), y))
    loss.backward()
    assert model.gate.weight.grad.abs().sum() > 0
    torch.optim.SGD(model.parameters(), lr=.1).step()
    _, weights = model.components(*x)
    torch.testing.assert_close(weights.sum(1), torch.ones(8))
    assert weights.std(0).max() > 0
