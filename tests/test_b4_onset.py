import torch

from b4_onset import onset_mask, weights
from background_study import fit


def test_onset_requires_observed_transition_and_resets():
    labels = [torch.tensor([1, 1, 0, 1, 1, 1, 0, 1]), torch.tensor([1, 0, 1, 1, 1])]
    assert onset_mask(labels, 2).nonzero().flatten().tolist() == [3, 4, 7, 10, 11]
    w = weights(labels, 2, 4)
    pos = torch.cat(labels).bool()
    torch.testing.assert_close(w[pos].sum(), pos.sum().float())
    assert (w[~pos] == 1).all()
    torch.testing.assert_close(w[3], 4 * w[5])


def test_unit_weight_reproduces_original_training():
    p = torch.randn(25, 18, 10, 2)
    refs = torch.randn(25, 18, 10, 4)
    y = (torch.arange(25) > 15).float()
    records = [(p, refs, y)]
    base = fit(records, "B4", 11)
    other = fit(records, "B4", 11, weights=weights([y], 5, 1))
    torch.testing.assert_close(base(p, refs), other(p, refs))
