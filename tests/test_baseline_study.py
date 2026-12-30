import numpy as np
import torch

from baseline_report import metrics, trailing
from baseline_study import batches, fit, normalize
from context_pilot import history


def test_context_stays_in_patient():
    frames = history(torch.tensor([0, 5, 7]), torch.tensor([0, 5, 5]), 4)
    assert frames.tolist() == [[0, 0, 0, 0], [5, 5, 5, 5], [5, 5, 6, 7]]


def test_prefix_invariance():
    x = torch.randn(100, 18, 256) * 5
    for mode in ["running", "mad", "window", "span4", "span8", "span16"]:
        torch.testing.assert_close(normalize(x, mode)[:65], normalize(x[:65], mode))
    z = np.arange(30)
    np.testing.assert_array_equal(trailing(z, 16)[:20], trailing(z[:20], 16))
    assert trailing(z, 16)[16] == 8.5


def test_sampling_and_ties():
    labels = [torch.tensor([0.0, 1.0]), torch.tensor([0.0] * 99 + [1.0])]
    ix, pos = batches(labels, "balanced", 1000, 16, 7)
    assert abs((ix < 2).float().mean() - 0.5) < 0.02
    assert abs(torch.cat(labels)[ix].mean() - 0.5) < 0.02
    assert abs(pos - 1) < 1e-4
    auc, ap, _ = metrics(np.zeros(4), np.array([1, 0, 0, 0]))
    assert auc == 0.5 and ap == 0.25


def test_lazy_normalization_matches_precomputed():
    xs = [torch.randn(n, 18, 256) * 5 for n in (8, 12, 5)]
    labels = [torch.arange(n).float() % 2 for n in (8, 12)]

    def predict(inputs, lazy):
        return next(
            fit("eegnet", [inputs], labels, 0.002, [2], "random", 7, 4, lazy=lazy)
        )[2][2]

    np.testing.assert_allclose(
        predict(xs, True), predict([normalize(x, "window") for x in xs], False)
    )
