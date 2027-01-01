import numpy as np
import pytest


def test_joint_rule_matches_frozen_detector():
    from low_fa_rules import signals
    from nested_b4 import evidence, signals as original

    pred = np.random.default_rng(733).normal(size=(991, 2)).astype("f")
    reference = original(evidence(pred)["joint"])["absolute_4"]
    np.testing.assert_array_equal(signals(pred)["absolute_4"], reference)


def test_prefix_stability_and_short_files():
    from low_fa_rules import signals

    rng = np.random.default_rng(226)
    pred = rng.normal(size=(1540, 2)).astype("f")
    expected = signals(pred)
    assert 1 < len(expected) <= 12
    # Include warmup, guard, and the sliding-window boundaries.
    for n in (0, 1, 2, 3, 7, 30, 31, 59, 60, 89, 90, 91, 661, 1261):
        future = pred.copy()
        future[n:] = rng.normal(10, 4, size=future[n:].shape)
        for values in (signals(pred[:n]), signals(future)):
            assert values.keys() == expected.keys()
            for key, score in values.items():
                assert np.isfinite(score).all()
                np.testing.assert_array_equal(score[:n], expected[key][:n])
        assert all(v.shape == (n,) for v in signals(pred[:n]).values())


def test_agreement_penalizes_disagreement_and_persistence_rejects_spikes():
    from low_fa_rules import signals

    x = np.zeros((40, 2), dtype="f")
    x[10] = 20
    x[20:30] = 5
    y = x.copy()
    y[20:30] = [11, -1]
    steady = signals(x)
    conflict = signals(y)
    assert steady["absolute_4"][27] == conflict["absolute_4"][27]
    assert conflict["agreement_4"][27] < steady["agreement_4"][27]
    assert steady["persistence_4"][11] < steady["absolute_4"][11]
    assert steady["bounded_6"][11] < steady["bounded_6"][27]
    assert all(v[27] > v[7] for v in steady.values())


def test_higher_background_adds_only_a_bounded_penalty_after_the_guard():
    from low_fa_rules import signals

    x = np.full((900, 2), -8, dtype="f")
    x[650:] = 3
    y = x.copy()
    y[200:650] = 2
    cold = signals(x)["background_6"]
    hot = signals(y)["background_6"]
    assert 0 < cold[660] - hot[660] <= 2
    assert cold[660] == cold[690]


@pytest.mark.parametrize("bad", [np.ones(5), np.ones((8, 3)), np.array([[1, np.nan]])])
def test_rejects_bad_predictions(bad):
    from low_fa_rules import signals

    with pytest.raises(ValueError):
        signals(bad)
