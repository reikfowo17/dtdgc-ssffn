import torch

from branch_probe import history, variants
from own_study import model_for, predict
from stability_probe import interleave


def test_history_is_causal_and_has_a_guard():
    x = torch.randn(300, 3, 10, 2)
    ref = history(x)
    x[180:] += 10
    torch.testing.assert_close(ref[:191], history(x)[:191])
    assert (ref[..., 1] >= 0.2).all()
    v = torch.log10((10 ** x[:180]).mean(-1) + 0.01)
    torch.testing.assert_close(ref[190, ..., 0], v.mean(0))


def test_same_examples_in_each_block():
    y = (torch.arange(640) % 5 == 0).float()
    idx = torch.randint(0, len(y), (160, 4))
    changed = interleave(idx, y)
    for a, b in zip(idx.split(40), changed.split(40), strict=True):
        assert torch.equal(a.flatten().sort().values, b.flatten().sort().values)
        counts = y[b].sum(1)
        assert counts.max() - counts.min() <= 1


def test_branch_means_and_magnitude():
    z = torch.arange(12.0).view(4, 3)
    torch.testing.assert_close(variants(z)["drop_rep"], z[:, :2].mean(1))
    p = torch.zeros(5, 18, 10, 2)
    b = history(p)
    for mode in ("magnitude", "recent"):
        assert predict(model_for(mode), mode, (p, b, None)).shape == (5, 1)
