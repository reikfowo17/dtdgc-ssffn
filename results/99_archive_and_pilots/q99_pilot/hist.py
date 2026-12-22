import sys,json,numpy as np
sys.path.insert(0,'.')
from src.fa_calibration import Case,runs,merge,split_long,overlaps,PAD
from src.causal_norm import causal_ewma
n,d,sd,M,S=sys.argv[1:6]
KS=(5,10,20)
cases=[f'chb{i:02}' for i in range(1,25)]
def smooth(l,bounds,k):
    o=[]
    for a,b in bounds:
        c=np.concatenate(([0],np.cumsum(l[a:b],dtype=np.float64)));i=np.arange(1,b-a+1);j=np.maximum(0,i-k)
        o+=[(c[i]-c[j])/(i-j),np.full(PAD,np.nan)]
    return np.concatenate(o)
E=np.sinh(np.linspace(-7,7,6001))
def history(x,step=60,warm=600):
    i=np.clip(np.searchsorted(E,x,'right'),0,6001);H_=np.zeros(6002,np.int64);m=0
    rk=np.zeros(len(x),np.float32);q9=np.full(len(x),np.nan,np.float32);q99=q9.copy();V=np.r_[E[0],E]
    for a in range(0,len(x),step):
        j=i[a:a+step]
        if m>=warm:
            cs=np.cumsum(H_);g=m-np.where(j>0,cs[j-1],0);rk[a:a+step]=-np.log10((g+1)/(m+1))
            q9[a:a+step]=V[np.searchsorted(cs,.99*m)];q99[a:a+step]=V[np.searchsorted(cs,.999*m)]
        np.add.at(H_,j,1);m+=len(j)
    return rk,q9,q99
def count(c,st,t):
    a,b=merge(*runs(st>=t),30);hit=overlaps(c.sz_start-30,c.sz_end+30,a,b).sum()
    x,y=split_long(a,b,300);return hit,(~overlaps(x,y,c.det_start,c.det_end)).sum()
G={};meta=[]
grid=np.r_[-np.geomspace(60,.5,10),0,np.geomspace(.3,250,34)]
TH={'raw':grid,'ewma':np.linspace(1,16,40),'ewma_carry':np.linspace(1,16,40),'rank':np.linspace(1.2,5,40),'minus_q99':np.r_[-4,-2,-1,-.5,-.2,-.1,0,np.geomspace(.05,200,33)],'minus_q999':np.r_[-20,-12,-8,-5,-3,-2,-1,-.5,-.2,-.1,0,np.geomspace(.05,100,29)]}
import time;t0=time.time()
for cs in cases:
    p=f'results/04_chb_benchmark/{d}_s{sd}/{cs}_probs.npz';z=np.load(p)
    if f'{M}_logit' not in z.files: continue
    l=z[f'{M}_logit'].astype(np.float64);c=Case(p);meta.append(('chb01' if cs=='chb21' else cs,len(c.sz_start),c.hours))
    ew=np.nan_to_num(causal_ewma(l,bounds=c.bounds),nan=-9);ec=np.nan_to_num(causal_ewma(l,bounds=None),nan=-9)
    for k in KS:
        s=smooth(l,c.bounds,k);ok=~np.isnan(s);h=history(s[ok]);st={'raw':s,'ewma':smooth(ew,c.bounds,k),'ewma_carry':smooth(ec,c.bounds,k)}
        for tag,v in (('rank',h[0]),('minus_q99',s[ok]-h[1]),('minus_q999',s[ok]-h[2])):
            o=np.full(len(s),np.nan);o[ok]=np.nan_to_num(v,nan=-99);st[tag]=o
        for tag,o in st.items(): G.setdefault((tag,k),[]).append([count(c,o,t) for t in TH[tag]])
print('scan %.0fs'%(time.time()-t0),flush=True)
subj=np.array([m[0] for m in meta]);N=np.array([m[1] for m in meta]);H=np.array([m[2] for m in meta]);out={}
for tag in ('raw','ewma','ewma_carry','rank','minus_q99','minus_q999'):
    R=[]
    for k in KS: R+=np.array(G[tag,k]).transpose(1,0,2).tolist()
    R=np.array(R,float);hit,fa=R[:,:,0],R[:,:,1];sel=np.zeros((len(N),2))
    for i in range(len(N)):
        o=subj!=subj[i];r=fa[:,o].sum(1)/H[o].sum();q=np.where(r<=1,hit[:,o].sum(1)-1e-3*r,-1).argmax();sel[i]=hit[q,i],fa[q,i]
    us=np.unique(subj);per=[sel[subj==u,0].sum()/N[subj==u].sum() for u in us]
    out[tag]=per;print(n,sd,M,'%-11s pooled %.1f per-person %.1f FA/h %.2f median-person FA/h %.2f'%(tag,100*sel[:,0].sum()/N.sum(),100*np.mean(per),sel[:,1].sum()/H.sum(),np.median(sel[:,1]/H)),flush=True)
json.dump(out,open(f'{S}/hist_{n}_{sd}_{M}.json','w'))
