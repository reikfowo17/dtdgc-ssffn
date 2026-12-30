import numpy as np
import torch

from fresh_report import combine, streams, strict_hits, summarize
from fresh_scores import CAL, TEST, anomaly


def test_fixed_split():
    assert set(TEST).isdisjoint((*range(1, 15), 21, *CAL))
    assert len(set(TEST)) == 4


def test_two_sided_causal():
    p = torch.zeros(300, 18, 10, 2)
    p[220, :, 0] = 1
    p[221, :, 1] = -1
    z = anomaly(p)
    assert z[220] > 4 and z[221] > 4
    p[222:] = 3
    np.testing.assert_array_equal(anomaly(p)[:222], z[:222])


def test_shared_cutoff_and_strict_scoring(tmp_path):
    y = np.zeros(200)
    y[70:80] = 1
    c, _ = streams(tmp_path / "case.npz", {"y": y, "anomaly": np.zeros(200)})
    a = np.ones(200)
    b = a.copy()
    a[66] = 0.01
    b[80] = 0.01
    scores = {"shuffle_7": a, "anomaly": b}
    s = combine(scores, "shuffle+two", 7)
    assert c.evaluate(s, 0.02)["detected"] == 1
    assert strict_hits(c, s, 0.02) == []
    b[74] = 0.01
    assert strict_hits(c, combine(scores, "shuffle+two", 7), 0.02) == [4]
    assert strict_hits(c, combine(scores, "shuffle", 7), 0.02) == []


def test_pooled_rates():
    rows = [
        {
            "mode": "x",
            "budget": 1,
            "seed": 7,
            "seizures": n,
            "hit": 1,
            "during": 1,
            "fa": 2,
            "hours": h,
            "alarm_s": 20,
        }
        for n, h in [(1, 2), (3, 3)]
    ]
    r = next(summarize(rows))
    assert (
        r["fa_h"] == 0.8 and r["sensitivity"] == 50 and r["alarm_seconds_per_run"] == 40
    )
