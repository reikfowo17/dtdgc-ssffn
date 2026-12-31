import numpy as np

from b4_latency import RULES, alarm, offsets, summary
from fresh_report import streams


def test_alarm_rules_do_not_use_future(tmp_path):
    x = np.random.default_rng(19).normal(size=210)
    y = np.zeros(len(x))
    a, _ = streams(tmp_path / "a.npz", {"y": y, "b4": x})
    x[120:] += 10
    b, _ = streams(tmp_path / "b.npz", {"y": y, "b4": x})
    for rule in RULES.values():
        np.testing.assert_allclose(alarm(a, rule)[:120], alarm(b, rule)[:120])
    slow = a.score_stream("CP", 10, 3)
    fast = a.score_stream("CP", 5, 2)
    np.testing.assert_array_equal(
        alarm(a, RULES["dual5"]) <= 0.1, (slow <= 0.1) | (fast <= 0.05)
    )


def test_pairing_keeps_misses_in_place(tmp_path):
    y = np.zeros(210)
    y[55:70] = 1
    y[155:175] = 1
    c, _ = streams(tmp_path / "multi.npz", {"y": y, "b4": np.zeros_like(y)})
    s = np.ones(210)
    s[160] = 0
    assert offsets(c, s, 0.1) == [None, 5]
    common = {"fa": 2, "hours": 1}
    r = summary(
        [{**common, "offsets": [None, 5, 3]}], [{**common, "offsets": [8, 9, None]}]
    )
    assert r["paired"] == 1 and r["saved"] == 4
    assert r["lost"] == r["gained"] == 1
