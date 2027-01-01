import numpy as np
import pytest


def test_guard_rejects_wrong_fold_and_session_alias():
    import low_fa as lf

    groups = lf.base.assignments()
    with pytest.raises(ValueError):
        lf.check_source(groups["chb01"], "chb21", "chb21_19.edf", groups)
    with pytest.raises(ValueError):
        lf.check_source(groups["chb01"], "chb03", "chb01_03.edf", groups)


def test_grid_matches_independent_event_scoring():
    import low_fa as lf
    from audit_nested import evaluate_alarm

    rng = np.random.default_rng(7)
    arrays, targets = [], []
    for i in range(8):
        y = np.zeros(3600, bool)
        y[123:150] = True
        s = rng.normal(size=len(y))
        s[y] += 4
        s[155:158] += 3
        s[[0, -1]] += 2
        arrays.append(s)
        targets.append(y)
    target = lf.target_for(targets)
    grid = lf.thresholds(arrays, target)
    for budget in lf.BUDGETS.values():
        row = lf.choose({"absolute_4": grid}, budget)
        results = [evaluate_alarm(s >= row["threshold"], [(123,150)]) for s in arrays]
        assert sum(r[0][0] is not None for r in results) == row["hits"]
        assert sum(r[1] for r in results) == row["fa"]
        assert sum(r[2] for r in results) == row["strict_fa"]
        assert row["strict_fa"] < budget * row["hours"]
        assert row["alarm_s"] <= 0.05 * 3600 * row["hours"]


def test_selection_never_relaxes_budget_and_handles_flatline():
    import low_fa as lf
    scores = [np.ones(3600)]
    target = lf.target_for([np.zeros(3600,dtype=bool)])
    row = lf.choose({"absolute_4":lf.thresholds(scores, target)}, .5)
    assert row["threshold"] > 1 and row["alarm_s"] == 0
    row.pop("rule")
    rejected = dict(row, threshold=.1, hits=10, hours=2., strict_fa=1)
    assert lf.choose({"absolute_4":[row,rejected]}, .5)["hits"] == 0

