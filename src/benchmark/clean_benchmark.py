import argparse
import copy
import io
import json
import os
import re
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

import numpy as np
from scipy.signal import butter, sosfilt

from . import hard_background as hb
from . import window_benchmark as bm
from ..data import FS, parse_summary
from ..montage import CHANNELS

CHB = 'https://physionet-open.s3.amazonaws.com/chbmit/1.0.0'
HEL = 'https://zenodo.org/records/2547147/files'
CASES = {'chb': tuple(f'chb{i:02}' for i in range(1, 25)), 'helsinki': tuple(f'eeg{i}' for i in range(1, 80))}
BUDGETS = (60, 180, 300)
SOS = butter(4, (0.5, 50), btype='bandpass', fs=FS, output='sos')


def subject(case):
    return 'chb01' if case == 'chb21' else case


def other_cases(case, cases):
    return sorted(c for c in cases if subject(c) != subject(case))


def consensus(a):
    a = np.asarray(a)
    if a.ndim != 2 or a.shape[0] != 3:
        raise ValueError('Expected exactly three annotations')
    valid = np.isin(a, [0, 1]).all(axis=0)
    return np.where(valid, np.where((a == 1).sum(axis=0) >= 2, 4, 0), -1).astype(np.int8)


def first_cut(y):
    events = bm._runs(y == bm.ICTAL)
    return next((b for _, b in events[:-1] if (y[:b] == 0).any()), None)


def calibration(y, seconds):
    pos, neg = (np.flatnonzero(y == c) for c in (bm.ICTAL, 0))
    if not len(pos) or not len(neg) or len(pos) + len(neg) < seconds:
        return np.empty(0, dtype=int)
    npos = max(seconds - len(neg), min(seconds // 2, len(pos)))
    return np.sort(np.r_[pos[:npos], neg[:seconds - npos]])


def neonatal_electrode(label):
    match = re.fullmatch(r'EEG\s+([A-Z][A-Z0-9]*)-REF', label.strip().upper())
    if not match:
        return None
    raw = match[1]
    return {'T3': 'T7', 'T4': 'T8', 'T5': 'P7', 'T6': 'P8'}.get(raw, raw)


def atomic_json(path, data):
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    tmp.replace(path)


def download(url, dst=None):
    import shutil
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as r:
                if dst is None:
                    return r.read()
                with dst.open('wb') as f:
                    shutil.copyfileobj(r, f, 1024 * 1024)
                return dst
        except OSError:
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


@contextmanager
def edf(case, name, raw_dir):
    import mne
    local = raw_dir / case / name if raw_dir else None
    if local is not None and local.is_file():
        yield mne.io.read_raw_edf(local, preload=False, verbose='ERROR')
        return
    url = f'{CHB}/{case}/{quote(name)}' if case.startswith('chb') else f'{HEL}/{name}?download=1'
    with tempfile.TemporaryDirectory(prefix='full-eeg-') as temp:
        path = download(url, Path(temp) / name)
        yield mne.io.read_raw_edf(path, preload=False, verbose='ERROR')


def windows(raw, start, stop, neonatal):
    from ..data import referential_electrodes

    if raw.info['sfreq'] != FS or not 0 <= start < stop <= raw.n_times // FS:
        raise ValueError(f'Invalid EEG sampling rate or interval: {raw.info["sfreq"]}, {start}:{stop}')
    labels = {}
    for i, name in enumerate(raw.ch_names):
        label = re.sub(r'-\d+$', '', name.strip().upper())
        labels.setdefault(label, i)
    sl = {'start': start * FS, 'stop': stop * FS}
    if not neonatal and all(ch in labels for ch in CHANNELS):
        signal = raw.get_data(picks=[labels[ch] for ch in CHANNELS], **sl)
    else:
        refs = ({label: i for i, name in enumerate(raw.ch_names) if (label := neonatal_electrode(name))}
                if neonatal else referential_electrodes(raw.ch_names))
        pairs = [ch.split('-') for ch in CHANNELS]
        needed = sorted({e for pair in pairs for e in pair})
        if any(e not in refs for e in needed):
            raise ValueError(f'Missing EEG electrodes: {[e for e in needed if e not in refs]}')
        z = dict(zip(needed, raw.get_data(picks=[refs[e] for e in needed], **sl), strict=True))
        signal = np.stack([z[a] - z[b] for a, b in pairs])
    shape = (len(CHANNELS), stop - start, FS)
    return (sosfilt(SOS, signal, axis=-1) * bm.UV).astype(np.float32).reshape(shape).transpose(1, 0, 2)


def chb_manifest():
    records = download(f'{CHB}/RECORDS').decode().splitlines()
    seizure_index = set(download(f'{CHB}/RECORDS-WITH-SEIZURES').decode().splitlines())
    all_cases = {}
    for case in CASES['chb']:
        text = download(f'{CHB}/{case}/{case}-summary.txt').decode()
        known = {r.filename: r.seizures for r in parse_summary(text)}
        out = []
        for path in records:
            c, name = path.strip().split('/')
            if c == case:
                if path in seizure_index and name not in known:
                    raise ValueError(f'{path}: seizure index without summary intervals')
                out.append((name, known.get(name, ())))
        if not out or set(known) - {n for n, _ in out}:
            raise ValueError(f'{case}: incomplete EDF manifest')
        all_cases[case] = out
    return all_cases


def hel_manifest():
    matrices = [np.genfromtxt(io.BytesIO(download(f'{HEL}/annotations_2017_{c}.csv?download=1')),
                              delimiter=',', skip_header=1) for c in 'ABC']
    if len({m.shape for m in matrices}) != 1 or matrices[0].shape[1] != 79:
        raise ValueError(f'Unexpected shapes: {[v.shape for v in matrices]}')
    return {case: consensus(np.stack([m[:, i] for m in matrices]))
            for i, case in enumerate(CASES['helsinki'])}


def cached_manifest(dataset, cache):
    path = cache / f'{dataset}_manifest.json'
    if not path.is_file():
        manifest = chb_manifest() if dataset == 'chb' else {c: y.tolist() for c, y in hel_manifest().items()}
        atomic_json(path, manifest)
    manifest = json.loads(path.read_text(encoding='utf-8'))
    return manifest if dataset == 'chb' else {c: np.asarray(y, dtype=np.int8) for c, y in manifest.items()}


def protocol(case, manifest):
    if case.startswith('eeg'):
        y = manifest[case]
        events = bm._runs(y == bm.ICTAL)
        first = events[0][1] if events else None
        cut = first_cut(y)
        if cut is None and events and not (y[:first] == 0).any():
            first = None
        return f'{case}.edf', cut or first, [(f'{case}.edf', cut or 0, y)]
    records = manifest[case]
    idx = next(i for i, (_, intervals) in enumerate(records) if intervals)
    first_file, intervals = records[idx]
    first = intervals[0][1]
    return first_file, first, [(name, first if i == idx else 0, iv)
                               for i, (name, iv) in enumerate(records) if i >= idx]


def labels(raw, label, neonatal):
    n = raw.n_times // FS
    if neonatal:
        y = np.full(n, -1, dtype=np.int8)
        size = min(n, len(label))
        y[:size] = label[:size]
        return y
    y = np.zeros(n, dtype=np.int8)
    for a, b in label:
        if not 0 <= a < b <= n:
            raise ValueError(f'Invalid seizure {a}:{b} for duration {n}')
        y[a:b] = bm.ICTAL
    return y


def causal_windows(x, idx, context_s=1):
    idx = np.asarray(idx, dtype=np.int64)
    if context_s <= 1:
        return x[idx]
    offsets = np.arange(context_s - 1, -1, -1, dtype=np.int64)
    seq_idx = np.maximum(0, idx[:, None] - offsets[None, :])
    return x[seq_idx]


def sampled(x, y, seed, limit, repeat=False, context_s=1):
    rng = np.random.default_rng(seed)
    ids = [np.flatnonzero(y == c) for c in (0, bm.ICTAL)]
    picked = []
    for ix in ids:
        if not len(ix):
            continue
        unique = rng.choice(ix, min(len(ix), limit), replace=False)
        if repeat and len(unique) < limit:
            unique = np.r_[unique, rng.choice(ix, limit - len(unique), replace=True)]
        picked.append(unique)
    if not picked:
        raise ValueError('No labeled EEG available for training')
    idx = np.concatenate(picked)
    z = causal_windows(x, idx, context_s).copy()
    if repeat:
        noisy = np.sort(np.unique(idx, return_index=True)[1])
        mask = np.ones(len(idx), bool)
        mask[noisy] = False
        z[mask] += rng.normal(size=z[mask].shape).astype(np.float32) * z[mask].std(-1, keepdims=True) * 0.1
    return z.astype(np.float16), (y[idx] == bm.ICTAL).astype(np.int64)


def prepare(case, manifest, args):
    target = args.cache / f'{case}.npz'
    if target.is_file():
        return
    context_s = getattr(args, 'context_s', 1)
    name, end, files = protocol(case, manifest)
    neonatal = case.startswith('eeg')
    label = files[0][2]
    with edf(case, name, args.raw_dir) as raw:
        y = labels(raw, label, neonatal)
        stop = end or len(y)
        x, y = windows(raw, 0, stop, neonatal), y[:stop]
    xcp, ycp = sampled(x, y, args.seed, args.source_cap, context_s=context_s)
    payload = {'xcp': xcp, 'ycp': ycp}
    has_holdout = (files[0][1] > 0 and
                   (bool(first_cut(label)) if neonatal else
                    any(iv for _, _, iv in files[1:]) or len(files[0][2]) > 1))
    if has_holdout and np.unique(y[y >= 0]).size == 2:
        payload['xps'], payload['yps'] = sampled(x, y, args.seed, 400, repeat=True, context_s=context_s)
        for n in BUDGETS:
            idx = calibration(y, n)
            if len(idx):
                payload[f'x{n}'] = causal_windows(x, idx, context_s).astype(np.float16)
                payload[f'y{n}'] = (y[idx] == bm.ICTAL).astype(np.int64)
    tmp = target.with_suffix('.tmp.npz')
    np.savez(tmp, **payload)
    tmp.replace(target)
    bm.log(f'{case}: prepared {len(xcp)} source clips, PS={"xps" in payload}, FT={[n for n in BUDGETS if f"x{n}" in payload]}')


def fit(x, y, args, device, epochs, norm=None, model=None):
    from ..original.reproduction.paper_run import Normalizer

    if len(np.unique(y)) != 2:
        raise ValueError('Model training requires both classes')
    x = x.astype(np.float32)
    if norm is None:
        norm = Normalizer('train')
        norm.fit(x)
    rate = args.ft_lr if model is not None else args.lr
    model, info = bm.fit(x, y, norm, args, device, epochs, rate, model=model)
    return model, norm, info


def background_arms(case, sources, base, cp_data, args, device):
    fitted, record = {}, {}
    jobs = [('CP', sources, cp_data, args.source_cap, args.source_cap, args.cp_epochs)]
    if 'PS' in base:
        with np.load(args.cache / f'{case}.npz') as z:
            jobs.append(('PS', [case], (z['xps'], z['yps']), 400, 400, args.ps_epochs))
    for name, cases, (x, y), used, k, epochs in jobs:
        model, norm, _ = base[name]
        extra = {'rand': [], 'hard': []}
        record[name] = {}
        for c in cases:
            got, record[name][c] = hb.extra_background(hb.load_pool(args.pool / f'{c}.npz'), model, norm, args,
                                                       device, used, k)
            for arm, v in got.items():
                extra[arm].append(v)
        for arm, parts in extra.items():
            add = np.concatenate(parts)
            if len(add):
                fitted[f'{name}_{arm}'] = fit(np.concatenate((x, add)), np.r_[y, np.zeros(len(add), np.int64)],
                                              args, device, epochs, norm=norm)
    return fitted, record


def fold(case, manifest, args, device):
    dest = args.out / f'{case}.json'
    if dest.is_file():
        return
    sources = other_cases(case, args.cohort)
    if any(not (args.cache / f'{c}.npz').is_file() for c in sources):
        raise ValueError(f'{case}: incomplete training cohort')
    xx, yy = [], []
    for c in sources:
        with np.load(args.cache / f'{c}.npz') as z:
            xx.append(z['xcp'])
            yy.append(z['ycp'])
    arms = getattr(args, 'pool', None) is not None
    cp_data = np.concatenate(xx), np.concatenate(yy)
    del xx, yy
    cp, norm, info = fit(*cp_data, args, device, args.cp_epochs)
    fitted = {'CP': (cp, norm, info)}
    with np.load(args.cache / f'{case}.npz') as z:
        if 'xps' in z:
            fitted['PS'] = fit(z['xps'], z['yps'], args, device, args.ps_epochs)
        for n in () if arms else BUDGETS:
            if f'x{n}' in z:
                fitted[f'FT{n}'] = fit(z[f'x{n}'], z[f'y{n}'], args, device, args.ft_epochs,
                                      norm=norm, model=copy.deepcopy(cp))
    mined = None
    if arms:
        more, mined = background_arms(case, sources, fitted, cp_data, args, device)
        fitted.update(more)
    del cp_data
    bm.log(f'{case}: trained {list(fitted)}; now scanning continuous EEG')
    _, _, files = protocol(case, manifest)
    rng = np.random.default_rng(args.seed)
    cats, block_ids, file_ids, secs, file_meta, positives = [], [], [], [], [], []
    scores = {m: [] for m in fitted}
    context_s = getattr(args, 'context_s', 1)
    bg_shape = (0, context_s, len(CHANNELS), FS) if context_s > 1 else (0, len(CHANNELS), FS)
    background = np.empty(bg_shape, np.float32)
    priorities = np.empty(0)
    block = 0
    neonatal = case.startswith('eeg')
    for name, start, annotations in (files[:1] if args.smoke else files):
        with edf(case, name, args.raw_dir) as raw:
            y = labels(raw, annotations, neonatal)
            if start >= len(y):
                continue
            for a, b in bm._runs(y[start:] >= 0):
                a, b = a + start, b + start
                if args.smoke:
                    b = min(b, a + 64)
                x = windows(raw, a, b, neonatal)
                yy = y[a:b]
                cats.append(yy)
                secs.append(np.arange(a, b))
                block_ids.append(np.full(b - a, block))
                file_ids.append(np.full(b - a, len(file_meta)))
                block += 1
                for m, (model, normalizer, _) in fitted.items():
                    scores[m].append(bm.predict_stream(model, normalizer, x, device, batch=args.eval_batch,
                                                       logit=True))
                pos_idx = np.flatnonzero(yy == bm.ICTAL)
                positives.append(causal_windows(x, pos_idx, context_s))
                nx = np.flatnonzero(yy == 0)
                q = rng.random(len(nx))
                top = np.argsort(q)[:2000]
                combined_q = np.r_[priorities, q[top]]
                keep = np.argsort(combined_q)[:2000]
                background = np.concatenate((background, causal_windows(x, nx[top], context_s)))[keep]
                priorities = combined_q[keep]
            file_meta.append({'file': name, 'start': start, 'seconds': len(y)})
    if not cats:
        raise ValueError(f'{case}: no labeled held-out EEG')
    y, groups, fids, sec = map(np.concatenate, (cats, block_ids, file_ids, secs))
    pos = np.concatenate(positives)
    nx = np.concatenate((pos, background))
    ny = np.arange(len(nx)) < len(pos)
    report = {'case': case, 'subject': subject(case), 'cross_patient_sources': sources,
              'test_files': file_meta, 'protocol': 'chronological-holdout-or-cp-only',
              'temporal': getattr(args, 'temporal', 'moderntcn'), 'context_s': context_s,
              'arch': getattr(args, 'arch', 'dtdgc'), 'stem': getattr(args, 'stem', None),
              'context': getattr(args, 'context', None), 'readout': getattr(args, 'readout', 'project'),
              'embed': getattr(args, 'embed', 'linear'),
              'context_norm': getattr(args, 'context_norm', 'layer'),
              'spectrum': getattr(args, 'spectrum', 'linear'),
              'graph': getattr(args, 'graph', 'dual'),
              'seed': args.seed, 'smoke': args.smoke, 'models': {},
              'source_cap': args.source_cap, 'channels': list(CHANNELS),
              'calibration_seconds': [n for n in BUDGETS if f'FT{n}' in fitted]}
    if mined is not None:
        report['background_arms'] = mined
    logits = {}
    for m, (model, normalizer, info) in fitted.items():
        logits[m] = np.concatenate(scores[m]).astype(np.float32)
        p = (1 / (1 + np.exp(-logits[m].astype(np.float64)))).astype(np.float32)
        scores[m] = p
        robust = {}
        conditions = [('clean', None, None)] + ([] if args.smoke or arms else [
            (f'{kind}:{level}', kind, level) for kind, levels in bm.PERTURBATIONS.items() for level in levels])
        for condition, kind, level in conditions:
            noise = np.random.default_rng(args.seed + 3000)
            transform = (lambda batch: bm.perturb(batch, kind, level, noise)) if kind else None
            pred = bm.predict(model, normalizer, nx, device, batch=args.eval_batch, transform=transform)
            robust[condition] = bm.window_metrics(pred, ny)
        report['models'][m] = {'training': info, 'window': bm.window_metrics(p, y == bm.ICTAL),
                               'events': [bm.event_metrics(p, y, groups, k) for k in bm.SMOOTHING],
                               'robustness': robust}
    np.savez_compressed(args.out / f'{case}_probs.npz', cat=y, file_idx=fids, block_idx=groups, sec=sec, **scores,
                        **{f'{m}_logit': v for m, v in logits.items()})
    atomic_json(dest, report)
    bm.log(f'{case}: saved {len(y)} test seconds')


def summarize(out):
    reports = [json.loads(f.read_text(encoding='utf-8')) for f in sorted(out.glob('*.json'))
               if f.name.startswith(('chb', 'eeg'))]
    names = ('CP', 'PS', *(f'FT{n}' for n in BUDGETS))
    cohorts = {'all_eligible': reports, **{f'paired_{m}': [r for r in reports if m in r['models']]
                                            for m in names if m != 'CP'}}
    table = {}
    for cohort, rs in cohorts.items():
        table[cohort] = {}
        for name in names:
            selected = [r for r in rs if name in r['models']]
            if not selected:
                continue
            models = [r['models'][name] for r in selected]
            event = {}
            for i, k in enumerate(bm.SMOOTHING):
                e = [m['events'][i] for m in models]
                n, d = sum(v['seizures'] for v in e), sum(v['detected'] for v in e)
                hours, fa = sum(v['background_hours'] for v in e), sum(v['false_alarms'] for v in e)
                latencies = [t for v in e for t in v['latencies_s']]
                event[k] = {'seizures': n, 'detected': d, 'sensitivity': d / n if n else None,
                            'background_hours': hours, 'false_alarms': fa, 'fa_per_hour': fa / hours if hours else None,
                            'median_latency_s': float(np.median(latencies)) if latencies else None}
            keys = ('auc', 'balanced_accuracy', 'sensitivity', 'specificity', 'f1')
            agg = lambda rows: {k: {'mean': bm._mean([v[k] for v in rows]),
                                    'n_defined': sum(v[k] is not None for v in rows)} for k in keys}
            table[cohort][name] = {'cases': len(selected), 'subjects': len({r['subject'] for r in selected}),
                                    'case_ids': [r['case'] for r in selected],
                                    'window': agg([m['window'] for m in models]), 'events': event,
                                    'robustness': {c: agg([m['robustness'][c] for m in models])
                                                   for c in models[0]['robustness']}}
    return table


def main():
    p = argparse.ArgumentParser(description='Independent binary EEG benchmark on CHB-MIT and Helsinki, with resumable per-recording outputs.')
    p.add_argument('phase', choices=('prepare', 'pool', 'run', 'summary'))
    p.add_argument('--dataset', choices=CASES, required=True)
    p.add_argument('--cohort', nargs='+')
    p.add_argument('--cases', nargs='+')
    p.add_argument('--cache', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--raw-dir', type=Path)
    p.add_argument('--pool', type=Path,
                   help='Folder of pre-seizure background pools; adds random and mined background arms, skips FT')
    p.add_argument('--seed', type=int, default=7)
    p.add_argument('--source-cap', type=int, default=128)
    p.add_argument('--ps-epochs', type=int, default=100)
    p.add_argument('--cp-epochs', type=int, default=15)
    p.add_argument('--ft-epochs', type=int, default=30)
    p.add_argument('--ft-lr', type=float, default=1e-4)
    p.add_argument('--lr', type=float, default=1e-3)
    p.add_argument('--batch-size', type=int, default=32)
    p.add_argument('--eval-batch', type=int, default=64)
    p.add_argument('--width', type=int, default=64)
    p.add_argument('--features', type=int, default=56)
    p.add_argument('--temporal', choices=('moderntcn', 'multiscale'), default='moderntcn')
    p.add_argument('--context-s', type=int, default=1)
    p.add_argument('--arch', choices=('dtdgc', 'eegnet', 'deepconvnet', 'tcn'), default='dtdgc',
                   help='eegnet, deepconvnet, tcn = external baselines')
    p.add_argument('--stem', choices=('single', 'multiscale'), help='Ablation override (default: from --temporal)')
    p.add_argument('--context', choices=('none', 'causal', 'mean', 'residual'),
                   help='Ablation override: causal = V1 multi-scale head, mean = plain average of the last '
                        'context-s seconds (control for extra input), residual = causal head plus a direct 1 s score; '
                        'default: from --temporal/--context-s')
    p.add_argument('--readout', choices=('project', 'channel_conv'), default='project',
                   help='Spectral graph readout: project = original 320->3584 FC, channel_conv = channel-preserving 1x1 conv')
    p.add_argument('--embed', choices=('linear', 'conv'), default='linear',
                   help='Spectral node embedding: linear = original 256->64 FC, conv = shared temporal filters with mean pooling')
    p.add_argument('--context-norm', choices=('layer', 'none'), default='layer',
                   help='LayerNorm inside the context head; none removes both layers')
    p.add_argument('--spectrum', choices=('linear', 'log'), default='linear',
                   help='Wavelet magnitude scale: log = log magnitude standardized per scale on training batches')
    p.add_argument('--graph', choices=('dual', 'none'), default='dual',
                   help='none = identity propagation: same layers and parameters, no message passing between channels')
    p.add_argument('--log-every', type=int, default=0)
    p.add_argument('--device', default='auto')
    p.add_argument('--smoke', action='store_true')
    args = p.parse_args()
    if args.arch != 'dtdgc' and (args.stem or args.readout != 'project' or args.embed != 'linear'
                                 or args.spectrum != 'linear' or args.graph != 'dual'):
        p.error(f'{args.arch} does not take --stem/--readout/--embed/--spectrum/--graph')
    if args.arch in ('deepconvnet', 'tcn') and (args.context_s != 1 or args.context):
        p.error(f'{args.arch} takes single 1 s windows: no --context-s/--context')
    if args.arch == 'eegnet' and (args.context_s > 1) != (args.context in ('causal', 'mean')):
        p.error('eegnet needs --context causal/mean together with --context-s > 1')
    if args.phase == 'pool' and args.pool is None:
        p.error('pool needs --pool')
    if args.pool is not None and args.dataset != 'chb':
        p.error('--pool is only defined for CHB-MIT')
    if args.context_norm != 'layer' and (args.arch != 'dtdgc' or args.context_s == 1):
        p.error('--context-norm none needs --arch dtdgc and --context-s > 1')
    args.cohort = args.cohort or CASES[args.dataset]
    cases = args.cases or args.cohort
    if set(args.cohort) - set(CASES[args.dataset]) or set(cases) - set(args.cohort):
        p.error('Unknown case or case outside cohort')
    args.cache.mkdir(parents=True, exist_ok=True)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.phase == 'summary':
        atomic_json(args.out / 'summary.json', summarize(args.out))
        return
    manifest = cached_manifest(args.dataset, args.cache)
    if args.phase == 'prepare':
        for c in cases:
            prepare(c, manifest, args)
    elif args.phase == 'pool':
        for c in cases:
            hb.prepare_pool(c, manifest, args, edf, windows)
    else:
        import torch
        from ..runtime import resolve_device

        torch.set_num_threads(min(4, os.cpu_count() or 1))
        device = resolve_device(args.device)
        for c in cases:
            fold(c, manifest, args, device)


if __name__ == '__main__':
    main()
