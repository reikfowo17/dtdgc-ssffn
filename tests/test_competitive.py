import numpy as np
import torch

from b4_onset import onset_mask
from competitive_report import RULES, alarm, calibrate, cross_validate, summarize
from competitive_temporal import Temporal, features
from competitive_train import resample
from competitive_verify import COMPONENTS, SEEDS, THRESHOLD, replay
from fresh_report import streams
from own_continuous import calibrate as original
from src.benchmark.causal_norm import causal_ewma


def test_resample_only_positive_slots():
    labels = [torch.tensor([0.0, 1.0, 1.0, 1.0, 0.0]), torch.tensor([1.0, 0.0, 1.0])]
    ix = torch.tensor([[0, 3, 4, 5], [0, 6, 0, 4]])
    new = resample(ix, labels, 1, 2, 7)
    pos = torch.cat(labels).bool()[ix]
    assert torch.equal(ix[~pos], new[~pos])
    assert onset_mask(labels, 1)[new[pos]].all()
    assert torch.equal(new, resample(ix, labels, 1, 2, 7))


def test_rules_match_reference(tmp_path):
    x = np.random.default_rng(4).normal(size=1100)
    y = np.zeros_like(x)
    y[600:640] = 1
    x[600:640] += 4
    case, _ = streams(tmp_path / "demo.npz", {"y": y, "x": x})
    for rule, (k, m) in RULES.items():
        s = alarm(causal_ewma(x), rule)
        ref = case.score_stream("CP", k, m)
        if rule == "dual":
            ref = np.fmin(ref, 2 * case.score_stream("CP", 5, 2))
        np.testing.assert_allclose(s, ref[: len(x)], atol=1e-12)
    assert calibrate([(case, s)])[::2] == original([(case, ref)])[:2]


def test_temporal_no_lookahead():
    p = torch.randn(130, 18, 10, 2)
    x = features(p)
    p[90:] += 4
    after = features(p)
    torch.testing.assert_close(x[:90], after[:90])
    net = Temporal(x.shape[1], True).eval()
    torch.testing.assert_close(net(x[None])[:, :90], net(after[None])[:, :90])
    torch.testing.assert_close(net(x[None])[0, 79], net(x[None, 65:80])[0, -1])


def test_selection_excludes_every_file_for_held_patient():
    candidates = []
    for preferred in (1, 2):
        rows = []
        for patient in (1, 2):
            common = {"patient": patient, "hours": 1, "alarm_s": 0, "fa": 0}
            rows.append({**common, "offsets": [3 if patient == preferred else None]})
            rows.append({**common, "offsets": [], "fa": int(patient != preferred)})
        candidates.append(({"preferred": preferred}, rows))
    held = cross_validate(candidates)
    assert all(r["patient"] != r["preferred"] for r in held)
    assert summarize(held)["hits"] == 0
    assert summarize(held)["fa_h"] == 0.5


def test_strong_anomaly_can_trigger_without_classifier_support():
    data = {f"{k}_{s}": np.zeros(200) for k in COMPONENTS for s in SEEDS}
    data["anomaly"] = np.zeros(200)
    data["anomaly"][100:120] = 5
    z = replay(data)
    assert not (alarm(z["learned_only"], "original") <= THRESHOLD).any()
    active = alarm(z["ensemble"], "original") <= THRESHOLD
    assert not active[:100].any()
    assert active[100:120].any()
    data["anomaly"][120:] = 20
    np.testing.assert_array_equal(z["ensemble"][:120], replay(data)["ensemble"][:120])
