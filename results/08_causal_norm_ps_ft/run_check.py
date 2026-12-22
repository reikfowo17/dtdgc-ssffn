import sys, json, os, time
import numpy as np
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
from scipy.special import expit
sys.path.insert(0, os.getcwd())
from src import fa_calibration as fa
from src.causal_norm import causal_ewma
B = Path('results/04_chb_benchmark'); CASES = [f'chb{i:02}' for i in range(1, 25)]
def job(a):
    run, ax = a; raw, ew = [], []
    for c in CASES:
        p = B/run/f'{c}_probs.npz'; z = np.load(p)
        if f'{ax}_logit' not in z.files: continue
        l = z[f'{ax}_logit'].astype(float)
        for L, norm in ((raw, 0), (ew, 1)):
            k = fa.Case(p); s = causal_ewma(l, bounds=k.bounds) if norm else l
            k.tail = {'CP': expit(-s)}; k.from_logits = {'CP': True}; L.append(k)
    out = {}
    for n, L in (('raw', raw), ('ewma', ew)):
        r = fa.calibrate(L, ['CP'])['CP']
        out[n] = {pt: {'s': r[pt]['summary'], 'c': [{k: v for k, v in x.items() if k != 'latencies_s'} for x in r[pt]['per_case']]} for pt in ('1FA/h', '2FA/h')}
    return run, ax, out
if __name__ == '__main__':
    t = time.time(); ax = sys.argv[1]
    runs = [f'{m}_s{s}' for m in ('dtdgc','v1_channel_conv','eegnet','deepconvnet','tcn') for s in (7,11,23)]
    with ProcessPoolExecutor(4) as ex: R = {r: o for r, _, o in ex.map(job, [(r, ax) for r in runs])}
    json.dump(R, open(sys.argv[2], 'w')); print(ax, 'done', round(time.time()-t), 's')
