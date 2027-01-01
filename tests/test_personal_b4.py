from pathlib import Path

import numpy as np
import pytest
import torch


def test_budget_is_exact_and_only_uses_first_event():
    from personal_b4 import split_record, budget_indices
    y = np.zeros(700)
    y[298:320] = y[470:500] = 1
    cut, test = split_record(y)
    assert cut == 320 and test.sum() == 30
    for n in (60, 180, 300):
        ix = budget_indices(y[:cut], n)
        assert len(np.unique(ix)) == n and max(ix) < cut
        assert y[ix].sum() == 22
    with pytest.raises(ValueError):
        budget_indices(y[:cut], 321)


def test_exclude_both_sessions():
    from personal_b4 import sources
    for case in ("chb01", "chb21"):
        assert sources(case, ["chb01", "chb02", "chb21"]) == ["chb02"]


def test_fast_logits_match_networks_and_ignore_future():
    from personal_b4 import logits, make_inputs
    from competitive_train import Pooled
    from src.spectral.adaptive_background import AdaptiveBackground
    from src.spectral.features import extract
    from competitive_detector import predictions
    models = {"pool_7": Pooled().eval(), "hard_7": AdaptiveBackground("B4").eval()}
    x = np.random.default_rng(12).normal(size=(135,18,128))
    with torch.inference_mode():
        p, b = extract(x, power_only=True)
        ref, _ = predictions(p, b, {k:v.state_dict() for k,v in models.items()})
        actual = logits(models, *make_inputs(x))
        x[81:] *= 20
        later = logits(models, *make_inputs(x))
    for k in models:
        np.testing.assert_allclose(ref[k], actual[k], atol=1e-5, rtol=1e-5)
        np.testing.assert_allclose(actual[k][:81], later[k][:81], atol=1e-6)
        assert np.any(actual[k][81:] != later[k][81:])


def test_manifest_uses_summary_and_includes_seizure_free_files():
    from personal_b4 import study
    if not Path("data/personal/RECORDS").exists():
        pytest.skip("requires CHB manifests")
    cases = study()
    assert len(cases) == 24 and sum(map(len, cases.values())) == 474
    assert not cases["chb07"][-2].seizures and cases["chb07"][-1].seizures
    assert len(cases["chb24"]) == 22 and not cases["chb24"][1].seizures


def test_finetuning_keeps_cp_and_other_budgets_independent():
    from personal_b4 import adapt
    from src.spectral.adaptive_background import AdaptiveBackground
    model = AdaptiveBackground("B4").eval()
    initial = {k: v.clone() for k, v in model.state_dict().items()}
    p, b = torch.randn(300, 18, 10, 2), torch.randn(300, 18, 10, 4)
    y = torch.arange(300).ge(270).float()
    tuned = adapt(model, (p, b, y), 60, 7)
    assert not tuned.training
    assert not torch.equal(tuned.head[1].weight, model.head[1].weight)
    torch.testing.assert_close(model.state_dict(), initial, atol=0, rtol=0)
    p[30:270] += 100
    again = adapt(model, (p, b, y), 60, 7)
    torch.testing.assert_close(tuned.state_dict(), again.state_dict(), atol=0, rtol=0)


def test_paired_evaluation_matches_rapid_detector():
    from personal_b4 import ARMS, MODELS, SEEDS, alarms
    from competitive_train import Pooled
    from src.spectral.adaptive_background import AdaptiveBackground
    from src.spectral.features import extract
    from rapid_detector import detect
    nets = {f"{mode}_{s}": (Pooled() if mode == "pool" else AdaptiveBackground("B4")).eval()
            for mode in MODELS for s in SEEDS}
    x = np.random.default_rng(4).normal(size=(175, 18, 128))
    x[91:130] *= 100
    expected = detect(*extract(x, power_only=True), {k: v.state_dict() for k,v in nets.items()})
    flags = alarms({a+"_"+k: net for a in ARMS for k,net in nets.items()}, x)
    assert len(flags) == 20
    assert expected.any()
    for arm in ARMS:
        np.testing.assert_array_equal(expected, flags[arm+"_mean"])
