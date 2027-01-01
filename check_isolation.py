"""Block access to each outer group's labels while replaying calibration.

Refit a deterministic representative classifier without access to any of its
test labels. Compare logits with the originals before any clinical scoring.
"""
import json
import numpy as np
import nested_b4 as n


def verify():
    groups = n.assignments()
    source = n.manifest()
    planned = json.loads((n.OUT / "locked.json").read_text())
    read = n.labels
    checked = []
    try:
        for fold in sorted(set(groups.values())):
            held = [c for c, g in groups.items() if g == fold]
            blocked = set(n.files_for(source,held))
            accessed = set()

            def guarded(f):
                if f in blocked:
                    raise PermissionError(f"Forbidden outer fold label access for {f}")
                accessed.add(f)
                return read(f)

            n.labels = guarded
            chosen, _ = n.select(fold, groups, source)
            assert chosen == planned[str(fold)]["nested"]
            allowed = n.files_for(source,n.training_cases(groups,(fold,)))
            assert accessed == set(allowed)
            if fold == 0:
                models = n.fit_models(*n.training_rows(allowed))
                for f in sorted(blocked):
                    pred = n.predict(models,n.matrix(f))
                    original = np.load(n.OUT / "omit-0" / (f+".npy"))
                    np.testing.assert_array_equal(pred, original)
            checked.append(dict(fold=fold,blocked=len(blocked),opened=len(accessed),
                                calibration_identical=True,logits_refitted=fold==0))
            print(checked[-1],flush=True)
    finally:
        n.labels = read
    n.atomic(n.OUT / "isolation.json",checked)


if __name__ == "__main__":
    verify()
