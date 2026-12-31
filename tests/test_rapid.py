import numpy as np

from rapid_study import focus, stream, trailing


def test_trailing_window_is_causal_even_for_even_width():
    x = np.arange(20)
    np.testing.assert_allclose(
        trailing(x, 4),
        [np.mean(np.take(x, np.arange(i - 3, i + 1), mode="clip")) for i in range(20)],
    )


def test_rapid_scores_ignore_future_and_label():
    rng = np.random.default_rng(10)
    x = rng.normal(size=(600, 121))
    anomaly = rng.uniform(0.2, 2, 600)
    learned = rng.normal(size=600)
    expected = focus(x, anomaly)
    primary = stream(learned, anomaly, 7, 3, 0.5)
    x[:, 120] += 10
    x[390:] += 100
    anomaly[390:] += 20
    learned[390:] += 10
    np.testing.assert_allclose(focus(x, anomaly)[:390], expected[:390])
    np.testing.assert_allclose(stream(learned, anomaly, 7, 3, 0.5)[:390], primary[:390])


def test_sustained_relative_power_change_requires_history():
    x = np.zeros((300, 120))
    x[190:220, [81, 91]] = 3
    strong = focus(x, np.ones(len(x)))
    assert np.all(strong[:192] < 5.5)
    assert strong[205] > 5.5
    assert focus(x, np.full(len(x), 5))[205] < 5.5
