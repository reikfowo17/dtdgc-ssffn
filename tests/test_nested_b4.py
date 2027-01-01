import numpy as np
import pytest


def test_every_subject_is_excluded_in_both_levels():
    from nested_b4 import assignments, training_cases
    a = assignments()
    assert len(a) == 24 and a['chb01'] == a['chb21']
    for case, outer in a.items():
        assert case not in training_cases(a, (outer,))
        for inner in set(a.values()) - {outer}:
            fit = training_cases(a, (outer, inner))
            assert fit and not set(fit).intersection(c for c in a if a[c] in (outer, inner))


def test_input_guard_rejects_other_folds_and_tampering():
    from nested_b4 import ps_only
    keys = {f'PS_{m}_{s}': 3 for m in ('hard', 'pool') for s in (7,11,23)}
    state = {**keys, 'CP_pool_7': 13, 'FT300_hard_11': 25}
    clean = ps_only(state)
    assert len(clean)==6 and set(clean.values())=={3} and "hard_7" in clean
    del state["PS_hard_7"]
    with pytest.raises(ValueError):
        ps_only(state)


def test_future_scores_never_change_past_alarms():
    from nested_b4 import signals
    score = np.random.default_rng(4).normal(size=350)
    before = signals(score)
    score[139:] += 50
    after = signals(score)
    assert len(before) >= 2
    for name in before:
        np.testing.assert_allclose(before[name][:139], after[name][:139], atol=1e-6)
        assert not np.allclose(before[name][139:], after[name][139:])


def test_score_packing_is_equivalent_to_individual_recordings():
    from nested_b4 import packed_counts
    flags = [np.zeros(540, bool), np.zeros(77, bool)]
    flags[0][[1, 4, 106, 114, 238, 536]] = True
    flags[1][0] = True
    targets = [np.zeros_like(x) for x in flags]
    targets[0][100:119] = True
    targets[0][240:255] = True
    assert packed_counts(flags, targets)[:2] == (1, 3)


def test_calibration_counts_are_identical_to_reference(tmp_path):
    from nested_b4 import calibrate, packed, runs
    from rapid_validation import measure
    from src.benchmark.fa_calibration import Case, PAD
    rng = np.random.default_rng(500)
    ys, arrays, refs = [], [], []
    for i in range(8):
        y = np.zeros(3600,dtype=bool)
        y[400:470] = True
        value = rng.normal(size=len(y))
        value[410:444] += 4
        f = tmp_path / f"{i}.npz"
        np.savez(f,cat=4*y,block_idx=np.zeros(len(y)))
        refs.append(Case(f))
        arrays.append(value)
        ys.append(y)
    target = (*runs(packed(ys)), sum(c.hours for c in refs))
    params = calibrate(np.concatenate([np.pad(x,(0,PAD),constant_values=-np.inf)
                                       for x in arrays]),target)
    rows = [measure(c,x>=params["threshold"]) for c,x in zip(refs, arrays)]
    assert params["hits"] == sum(r["offsets"][0] is not None for r in rows)
    assert params["alarm_s"] == sum(r["alarm_s"] for r in rows)
    assert params["fa"] == sum(r["fa"] for r in rows) <= target[-1]


def test_outer_labels_never_read_during_selection(tmp_path, monkeypatch):
    import nested_b4 as n
    monkeypatch.setattr(n,"OUT",tmp_path)
    groups = n.assignments()
    source = {c: {"files":[c]} for c in groups}
    rng = np.random.default_rng(78)
    accessed = set()
    def read_labels(f):
        assert groups[f] != 0
        accessed.add(f)
        y = np.zeros(3600,bool)
        y[800:850] = True
        return y
    monkeypatch.setattr(n,"labels",read_labels)
    for case, inner in groups.items():
        if not inner:
            continue
        omit = [0,inner]
        path = tmp_path / ("omit-0-"+str(inner))
        path.mkdir(exist_ok=True)
        fit = n.training_cases(groups,omit)
        n.atomic(path/"roster.json",dict(training=fit,predicted=sorted(set(groups)-set(fit))))
        scores = rng.normal(size=(3600,2))
        scores[800:850] += 5
        np.save(path/(case+".npy"),scores)
    answer, choices = n.select(0,groups,source)
    assert len(choices) == 18 and answer["hits"] > 0
    assert accessed == set(n.training_cases(groups,[0]))


def test_temporal_context_ignores_future():
    from nested_b4 import expand
    x = np.random.default_rng(34).normal(size=(65,50)).astype("f")
    np.testing.assert_array_equal(expand(x[:44]), expand(x)[:44])

