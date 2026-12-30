import numpy as np
import pytest
import torch

from short_features import short
from src.spectral.bands import NCH, RATE
from screen import Pilot, metrics


@pytest.mark.parametrize("span,sizes", [(4, (1,)), (8, (1, 2))])
def test_short_features_are_causal(span, sizes):
    x = np.random.default_rng(7).normal(size=(24, NCH, RATE))
    a = short(x, span, sizes)
    x[18:] *= -3
    b = short(x, span, sizes)
    assert a.shape == (24, NCH, 4 * len(sizes))
    assert np.isfinite(a).all()
    np.testing.assert_array_equal(a[:18], b[:18])
    assert not np.array_equal(a[18:], b[18:])


def test_initial_multiscale_prediction_matches_baseline():
    torch.manual_seed(7)
    base = Pilot("baseline", 0).eval()
    torch.manual_seed(7)
    multi = Pilot("multi", 12).eval()
    p, b, r = torch.randn(4, 18, 10, 2), torch.randn(4, 18, 10), torch.randn(4, 18, 24)
    torch.testing.assert_close(base(p, b, r[:, :, :12]), multi(p, b, r))


def test_pilot_metrics():
    auc, ap = metrics(np.array([0.0, 2.0, 1.0, 3.0]), torch.tensor([0, 0, 1, 1]))
    assert auc == 0.75
    assert ap == pytest.approx(5 / 6)
