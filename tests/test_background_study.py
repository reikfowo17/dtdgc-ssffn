import numpy as np
import torch

from src.spectral.adaptive_background import (
    CONFIG,
    AdaptiveBackground,
    prior_mean,
    references,
)
from src.spectral.features import background, running
from src.spectral.three_branch import TRI, ThreeBranchNet


def test_prior_matches_cached_algorithm_and_sliding_means():
    x = np.random.default_rng(0).normal(size=(1250, 3))
    np.testing.assert_array_equal(prior_mean(x).astype(np.float16), running(x))
    for w in (30, 180, 600):
        actual = prior_mean(x, w)
        for t in (1, w, w + 1, 1200):
            np.testing.assert_allclose(
                actual[t], x[max(t - w, 0) : t].mean(0), atol=1e-12
            )


def test_robust_update_uses_past_and_limits_transients():
    x = np.zeros(100)
    x[40] = 10
    for width in (None, 30):
        clipped = prior_mean(x, width, True)
        assert clipped[40] == 0
        np.testing.assert_allclose(clipped[41] * 10, prior_mean(x, width)[41])
        assert clipped[41] > 0


def test_background_predictions_are_prefix_invariant():
    p = torch.randn(80, 18, 10, 2)
    b = torch.from_numpy(background(p.numpy())).float()
    altered = p.clone()
    altered[55:] += 3
    for robust in (False, True):
        ref = references(p, b, robust)
        changed = references(
            altered, torch.from_numpy(background(altered.numpy())).float(), robust
        )
        torch.testing.assert_close(ref[:56], changed[:56])
        for name, config in CONFIG.items():
            if robust == config[-1]:
                net = AdaptiveBackground(name).eval()
                torch.testing.assert_close(net(p, ref)[:55], net(altered, changed)[:55])


def test_b0_reproduces_change_branch():
    p = torch.randn(12, 18, 10, 2)
    b = torch.from_numpy(background(p.numpy())).float()
    torch.manual_seed(7)
    old = ThreeBranchNet(TRI[1:2]).eval()
    torch.manual_seed(7)
    new = AdaptiveBackground("B0").eval()
    torch.testing.assert_close(new(p, references(p, b, False)), old(p, b, None))
