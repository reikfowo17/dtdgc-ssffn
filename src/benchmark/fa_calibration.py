import argparse
import json
from pathlib import Path

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.special import expit

ICTAL = 4
COLLAR_S = 30
MERGE_S = 30
SZ_BEFORE, SZ_AFTER, SZ_MERGE, SZ_MAX = 30, 60, 90, 300
PAD = 400
SMOOTH = (1, 5, 10, 20)
PERSIST = (1, 3, 5, 10)
TAILS = np.array([0.5, 0.4, 0.3, 0.2, 0.15, 0.1, 0.05, 0.03, 0.02, 0.01, 5e-3, 2e-3, 1e-3, 5e-4, 1e-4, 5e-5,
                  1e-5, 5e-6, 1e-6, 1e-7, 1e-8, 1e-9, 1e-10, 1e-12, 1e-14, 1e-16, 1e-20, 1e-25, 1e-30, 1e-40,
                  1e-50, 1e-70, 1e-100])
MAX_ALARM_S = 300
BUDGETS = (1.0, 2.0)
MODELS = ("CP", "PS", "FT60", "FT180", "FT300")
DEFAULT = (10, 1, 0.5)
STATS = ("seizures", "detected", "false_alarms", "hours", "ref", "ref_hit", "hyp", "hyp_hit", "alarm_s",
         "false_alarm_s")


def logit(tail):
    return float(np.log1p(-tail) - np.log(tail))


def subject(case):
    return "chb01" if case == "chb21" else case


def other_cases(case, cases):
    return sorted(c for c in cases if subject(c) != subject(case))


def runs(mask):
    edges = np.diff(np.concatenate(([0], mask.astype(np.int8), [0])))
    return np.flatnonzero(edges == 1), np.flatnonzero(edges == -1)


def merge(starts, ends, gap):
    if not len(starts):
        return starts, ends
    keep = np.concatenate(([True], starts[1:] - ends[:-1] >= gap))
    return starts[keep], np.maximum.reduceat(ends, np.flatnonzero(keep))


def split_long(starts, ends, size):
    if not len(starts) or (ends - starts).max() <= size:
        return starts, ends
    s, e = [], []
    for a, b in zip(starts.tolist(), ends.tolist(), strict=True):
        cuts = list(range(a, b, size))
        s += cuts
        e += cuts[1:] + [b]
    return np.array(s), np.array(e)


def overlaps(a_start, a_end, b_start, b_end):
    if not len(b_start) or not len(a_start):
        return np.zeros(len(a_start), dtype=bool)
    i = np.searchsorted(b_start, a_end, side="left")
    ok = i > 0
    j = np.maximum(i - 1, 0)
    return ok & (b_end[j] > a_start)


class Case:
    def __init__(self, path):
        z = np.load(path)
        self.case = Path(path).name.removesuffix("_probs.npz")
        cat, block = z["cat"], z["block_idx"]
        cuts = np.flatnonzero(np.diff(block)) + 1
        self.bounds = list(zip(np.concatenate(([0], cuts)).tolist(), np.concatenate((cuts, [len(cat)])).tolist(),
                               strict=True))
        self.tail = {m: (expit(-z[f"{m}_logit"].astype(np.float64)) if f"{m}_logit" in z.files
                         else 1.0 - z[m].astype(np.float64)) for m in MODELS if m in z.files}
        self.from_logits = {m: f"{m}_logit" in z.files for m in self.tail}
        self.hours = float((cat != ICTAL).sum()) / 3600
        lab = self._pad(cat == ICTAL, False)
        self.sz_start, self.sz_end = runs(lab)
        self.det_start, self.det_end = merge(self.sz_start - COLLAR_S, self.sz_end + COLLAR_S, 0)
        self.ref_start, self.ref_end = merge(self.sz_start - SZ_BEFORE, self.sz_end + SZ_AFTER, 0)

    def _pad(self, x, fill):
        parts = []
        for a, b in self.bounds:
            parts += [x[a:b], np.full(PAD, fill, dtype=np.asarray(x).dtype)]
        return np.concatenate(parts)

    def score_stream(self, model, k, m):
        out = []
        for a, b in self.bounds:
            p = self.tail[model][a:b]
            w = sliding_window_view(np.concatenate((np.full(k - 1, np.nan), p)), k)
            s = np.nansum(w, axis=1) / np.minimum(np.arange(1, len(p) + 1), k)
            r = s.copy()
            for j in range(1, m):
                r[j:] = np.maximum(r[j:], s[:-j])
            r[:m - 1] = np.nan
            out += [r, np.full(PAD, np.nan)]
        return np.concatenate(out)

    def evaluate(self, stream, tail, latencies=False, max_alarm_s=MAX_ALARM_S):
        raw_s, raw_e = runs(stream <= tail)
        a_s, a_e = merge(raw_s, raw_e, MERGE_S)
        hit = overlaps(self.sz_start - COLLAR_S, self.sz_end + COLLAR_S, a_s, a_e)
        c_s, c_e = split_long(a_s, a_e, max_alarm_s) if max_alarm_s else (a_s, a_e)
        false = ~overlaps(c_s, c_e, self.det_start, self.det_end)
        fa = int(false.sum())
        h_s, h_e = split_long(*merge(raw_s, raw_e, SZ_MERGE), SZ_MAX)
        ref_hit = overlaps(self.sz_start - SZ_BEFORE, self.sz_end + SZ_AFTER, h_s, h_e)
        hyp_hit = overlaps(h_s, h_e, self.ref_start, self.ref_end)
        row = {"seizures": len(self.sz_start), "detected": int(hit.sum()), "false_alarms": fa, "hours": self.hours,
               "ref": len(self.sz_start), "ref_hit": int(ref_hit.sum()), "hyp": len(h_s), "hyp_hit": int(hyp_hit.sum()),
               "alarm_s": int((a_e - a_s).sum()), "false_alarm_s": int((c_e - c_s)[false].sum())}
        if latencies:
            lat = []
            for a, b in zip(self.sz_start[hit], self.sz_end[hit], strict=True):
                j = np.searchsorted(a_e, a - COLLAR_S, side="right")
                lat.append(int(max(a_s[j] - a, -COLLAR_S)))
            row["latencies_s"] = lat
        return row

    def grid(self, model):
        g = np.zeros((len(SMOOTH), len(PERSIST), len(TAILS), len(STATS)))
        for i, k in enumerate(SMOOTH):
            for j, m in enumerate(PERSIST):
                stream = self.score_stream(model, k, m)
                for t, q in enumerate(TAILS):
                    row = self.evaluate(stream, q)
                    g[i, j, t] = [row[s] for s in STATS]
        return g


def pooled(g):
    s = {name: g[..., i] for i, name in enumerate(STATS)}
    with np.errstate(invalid="ignore", divide="ignore"):
        sens = s["detected"] / s["seizures"]
        fah = s["false_alarms"] / s["hours"]
        rs, pr = s["ref_hit"] / s["ref"], np.where(s["hyp"] > 0, s["hyp_hit"] / s["hyp"], 0.0)
        f1 = np.where(rs + pr > 0, 2 * rs * pr / (rs + pr), 0.0)
    return np.nan_to_num(sens), np.nan_to_num(fah, nan=np.inf), np.nan_to_num(f1)


def choose(g, target):
    sens, fah, f1 = pooled(g)
    if target == "f1":
        flat = np.lexsort((fah.ravel(), -f1.ravel()))[0]
    else:
        ok = fah <= target
        if ok.any():
            score = np.where(ok, sens, -1.0)
            flat = np.lexsort((fah.ravel(), -score.ravel()))[0]
        else:
            flat = int(np.argmin(fah))
    return np.unravel_index(flat, sens.shape)


def summarise_rows(rows):
    tot = {s: sum(r[s] for r in rows) for s in STATS}
    lat = [v for r in rows for v in r.get("latencies_s", [])]
    rs = tot["ref_hit"] / tot["ref"] if tot["ref"] else None
    pr = tot["hyp_hit"] / tot["hyp"] if tot["hyp"] else 0.0
    per_case_fah = [r["false_alarms"] / r["hours"] for r in rows if r["hours"]]
    return {"cases": len(rows), "seizures": tot["seizures"], "detected": tot["detected"],
            "sensitivity": tot["detected"] / tot["seizures"] if tot["seizures"] else None,
            "fa_per_hour": tot["false_alarms"] / tot["hours"] if tot["hours"] else None,
            "median_case_fa_per_hour": float(np.median(per_case_fah)) if per_case_fah else None,
            "median_latency_s": float(np.median(lat)) if lat else None,
            "event_f1": (2 * rs * pr / (rs + pr) if rs and rs + pr else 0.0) if rs is not None else None,
            "event_sensitivity_szcore": rs, "event_precision_szcore": pr,
            "fa_per_day_szcore": (tot["hyp"] - tot["hyp_hit"]) / tot["hours"] * 24 if tot["hours"] else None,
            "false_alarm_minutes_per_hour": tot["false_alarm_s"] / 60 / tot["hours"] if tot["hours"] else None,
            "event_f1_subject_mean": float(np.mean([_f1(r) for r in rows if r["ref"]])) if any(r["ref"] for r in rows)
            else None}


def _f1(r):
    rs, pr = r["ref_hit"] / r["ref"], (r["hyp_hit"] / r["hyp"] if r["hyp"] else 0.0)
    return 2 * rs * pr / (rs + pr) if rs + pr else 0.0


def calibrate(cases, models=MODELS):
    report = {}
    for model in models:
        have = [c for c in cases if model in c.tail]
        if len({subject(c.case) for c in have}) < 2:
            continue
        grids = {c.case: c.grid(model) for c in have}
        points = {"default": None, "1FA/h": 1.0, "2FA/h": 2.0, "maxF1": "f1"}
        out = {}
        for name, target in points.items():
            rows, chosen = [], {}
            for c in have:
                if target is None:
                    k, m, q = DEFAULT
                else:
                    others = [grids[o.case] for o in have if subject(o.case) != subject(c.case)]
                    i, j, t = choose(np.sum(others, axis=0), target)
                    k, m, q = SMOOTH[i], PERSIST[j], float(TAILS[t])
                chosen[c.case] = {"smooth_s": k, "persist_s": m, "tail": q, "logit": logit(q)}
                rows.append({"case": c.case, **c.evaluate(c.score_stream(model, k, m), q, latencies=True)})
            out[name] = {"summary": summarise_rows(rows), "chosen": chosen, "per_case": rows}
        allg = np.sum(list(grids.values()), axis=0)
        oracle = {}
        for b in BUDGETS:
            i, j, t = choose(allg, b)
            sens, fah, f1 = pooled(allg)
            oracle[f"{b:g}FA/h"] = {"smooth_s": SMOOTH[i], "persist_s": PERSIST[j], "tail": float(TAILS[t]), "logit": logit(TAILS[t]),
                                    "sensitivity": float(sens[i, j, t]), "fa_per_hour": float(fah[i, j, t])}
        out["oracle_all_cases"] = oracle
        report[model] = out
    return report


def table(report):
    pct = lambda v: "--" if v is None else f"{100 * v:.1f}"
    num = lambda v: "--" if v is None else f"{v:.2f}"
    lines = ["| Model | Operating point | Cases | Seizures | Sensitivity | FA/h | Median case FA/h | False-alarm min/h "
             "| Latency (s) | Event-F1 pooled | Event-F1 subject mean |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for model, out in report.items():
        for name in ("default", "1FA/h", "2FA/h", "maxF1"):
            s = out[name]["summary"]
            lat = "--" if s["median_latency_s"] is None else f"{s['median_latency_s']:.0f}"
            lines.append(f"| {model} | {name} | {s['cases']} | {s['seizures']} | {pct(s['sensitivity'])} | "
                         f"{num(s['fa_per_hour'])} | {num(s['median_case_fa_per_hour'])} | "
                         f"{num(s['false_alarm_minutes_per_hour'])} | {lat} | {pct(s['event_f1'])} | "
                         f"{pct(s['event_f1_subject_mean'])} |")
    lines += ["", "Oracle (parameters chosen on all cases, optimistic reference):", "",
              "| Model | Budget | k | m | logit threshold | Sensitivity | FA/h |", "|---|---|---|---|---|---|---|"]
    for model, out in report.items():
        for b, o in out["oracle_all_cases"].items():
            lines.append(f"| {model} | {b} | {o['smooth_s']} | {o['persist_s']} | {o['logit']:.1f} | "
                         f"{pct(o['sensitivity'])} | {num(o['fa_per_hour'])} |")
    return "\n".join(lines) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description='Post-hoc false-alarm control on saved test probabilities (see docs/02-benchmark/hieu-chinh-nguong-fa.md).')
    p.add_argument("--probs", type=Path, required=True, help="Folder with <case>_probs.npz files")
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--cases", nargs="+", help="Restrict to these cases (e.g. to pair with a pilot)")
    p.add_argument("--models", nargs="+", default=list(MODELS))
    args = p.parse_args(argv)
    paths = sorted(args.probs.glob("*_probs.npz"))
    if args.cases:
        paths = [q for q in paths if q.name.removesuffix("_probs.npz") in args.cases]
    cases = [Case(q) for q in paths]
    report = calibrate(cases, args.models)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "calibration.json").write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    text = table(report)
    (args.out / "calibration.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
