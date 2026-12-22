import sys,json,numpy as np
sys.path.insert(0,'.')
from src.fa_calibration import Case,runs,merge,split_long,overlaps,COLLAR_S,MERGE_S,MAX_ALARM_S,PAD
from src.causal_norm import causal_ewma
n,d,sd,M=sys.argv[1:5]
cases=[f'chb{i:02}' for i in range(1,25)]
def smooth(l,bounds,k):
    o=[]
    for a,b in bounds:
        c=np.concatenate(([0],np.cumsum(l[a:b],dtype=np.float64)));i=np.arange(1,b-a+1);j=np.maximum(0,i-k)
        o+=[-(c[i]-c[j])/(i-j),np.full(PAD,np.nan)]
    return np.concatenate(o)
def ev(c,st,t):
    rs,re=runs(st<=t);a,b=merge(rs,re,MERGE_S)
    hit=overlaps(c.sz_start-COLLAR_S,c.sz_end+COLLAR_S,a,b);hit0=overlaps(c.sz_start,c.sz_end,a,b)
    x,y=split_long(a,b,MAX_ALARM_S);fa=(~overlaps(x,y,c.det_start,c.det_end)).sum()/c.hours
    return hit,hit0,fa
res={}
for cs in cases:
    p=f'results/04_chb_benchmark/{d}_s{sd}/{cs}_probs.npz';z=np.load(p)
    if f'{M}_logit' not in z.files: continue
    l=z[f'{M}_logit'].astype(np.float64);c=Case(p);bg=z['cat']!=4
    nl=causal_ewma(l,bounds=c.bounds)
    for tag,x in (('raw',l),('norm',nl)):
        x=np.nan_to_num(np.asarray(x,dtype=np.float64),nan=np.nanmin(x))
        for k in (1,5,10,20,30):
            st=smooth(x,c.bounds,k);v=np.sort(st[~np.isnan(st)])
            best=(np.zeros(len(c.sz_start),bool),)*2
            for q in np.unique(np.geomspace(3,len(v)*.15,45).astype(int)):
                h,h0,fa=ev(c,st,v[q])
                if fa<=1 and h.sum()>=best[0].sum(): best=(h,h0)
            res.setdefault(f'{tag}{k}',{})[cs]=[best[0].tolist(),best[1].tolist()]
    res.setdefault('dur',{})[cs]=(c.sz_end-c.sz_start).tolist()
json.dump(res,open(f'{sys.argv[5]}/ev_{n}_{sd}_{M}.json','w'));print(n,sd,M,'ok')
