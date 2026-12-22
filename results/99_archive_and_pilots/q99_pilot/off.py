import sys,json,time,numpy as np
sys.path.insert(0,'.')
from scipy.special import expit
from src import fa_calibration as fa
from src.causal_norm import causal_ewma
d,sd,M,S=sys.argv[1:5];methods=sys.argv[5].split(',')
src=open(f'{S}/hist.py').read();a=src.index('E=np.sinh');b=src.index('def count');exec(src[a:b])
if 'f' in sys.argv[6:]: fa.TAILS=np.unique(np.r_[fa.TAILS,np.linspace(.02,.7,24)])[::-1]
t0=time.time()
for m in methods:
    cs=[]
    for i in range(1,25):
        p=f'results/04_chb_benchmark/{d}_s{sd}/chb{i:02}_probs.npz';z=np.load(p)
        if f'{M}_logit' not in z.files: continue
        x=z[f'{M}_logit'].astype(np.float64);c=fa.Case(p)
        if m=='raw': s=x
        elif m=='ewma': s=causal_ewma(x,bounds=c.bounds)
        elif m=='ewma_carry': s=causal_ewma(x)
        else:
            rk,q9,q99=history(x)
            if m=='rank': t=np.clip(10.**-rk,1e-9,1-1e-9);s=np.log1p(-t)-np.log(t)
            else: s=np.nan_to_num(x-(q9 if m=='q99' else q99),nan=-9)
        c.tail={M:expit(-s)};c.from_logits={M:True};cs.append(c)
    per=fa.calibrate(cs,[M])[M];o=[]
    for pt in ('1FA/h','2FA/h'):
        r=per[pt]['per_case'];g={}
        for q in r: v=g.setdefault(fa.subject(q['case']),[0,0]);v[0]+=q['detected'];v[1]+=q['seizures']
        o.append('%s pooled %.1f person %.1f FA %.2f'%(pt,100*sum(q['detected'] for q in r)/sum(q['seizures'] for q in r),100*np.mean([a/b for a,b in g.values()]),sum(q['false_alarms'] for q in r)/sum(q['hours'] for q in r)))
        json.dump({k:v for k,v in g.items()},open(f'{S}/off_{d}_{sd}_{M}_{m}_{pt[0]}{"f" if "f" in sys.argv[6:] else ""}.json','w'))
    print(d,sd,M,'%-10s'%m,' | '.join(o),'%.0fs'%(time.time()-t0),flush=True)
