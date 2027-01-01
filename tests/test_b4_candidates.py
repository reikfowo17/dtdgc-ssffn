"""Synthetic data only. The detector receives no labels from the scored interval."""
import numpy as np
import pytest
import torch


def _data(n, zero=False):
    rng = np.random.default_rng(21)
    x = np.zeros((n, 18, 128), np.float32) if zero else rng.normal(size=(n, 18, 128)).astype("f")
    p = torch.tensor(rng.normal(size=(n, 18, 10, 2)), dtype=torch.float32)
    b = torch.tensor(rng.normal(size=(n, 18, 10, 4)), dtype=torch.float32)
    s = {f"{mode}_{seed}": rng.normal(size=n).astype("f")
         for mode in ("hard", "pool") for seed in (7, 11, 23)}
    prefix = (torch.tensor(rng.normal(size=(40, 18, 10, 2)), dtype=torch.float32),
              torch.tensor(rng.normal(size=(40, 18, 10, 4)), dtype=torch.float32),
              (torch.arange(40) >= 33).float())
    return x, p, b, s, prefix


def test_prefix_is_invariant_across_chunk_boundary():
    from b4_candidates import features
    x, p, b, s, prefix = _data(704)
    full = features(x, p, b, s, prefix)
    n = 561
    short = features(x[:n], p[:n], b[:n], {k: v[:n] for k,v in s.items()}, prefix)
    assert full.keys() == short.keys()
    for k, v in short.items():
        np.testing.assert_allclose(v, full[k][:n], atol=2e-5, rtol=2e-5, err_msg=k)


@pytest.mark.parametrize("n", [1, 3, 28, 90])
def test_short_flatlines_are_finite(n):
    from b4_candidates import features
    x, p, b, scores, prefix = _data(n, zero=True)
    result = features(x, p.zero_(), b.zero_(), scores, prefix)
    assert 0 < len(result) <= 50
    for v in result.values():
        assert v.dtype == np.float32 and v.shape == (n,) and np.isfinite(v).all()


def test_reject_foreign_logits():
    from b4_candidates import features
    x, p, b, scores, prefix = _data(21)
    scores["CP_hard_7"] = np.zeros(len(x))
    with pytest.raises(ValueError):
        features(x, p, b, scores, prefix)
