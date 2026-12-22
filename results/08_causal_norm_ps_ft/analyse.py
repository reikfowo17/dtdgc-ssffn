import json, sys, numpy as np
from scipy.stats import wilcoxon
R = json.load(open(sys.argv[1])); M = ('dtdgc','v1_channel_conv','eegnet','deepconvnet','tcn'); S=(7,11,23)
sub = lambda c: 'chb01' if c == 'chb21' else c
def vec(m, n, pt, k='sens'):
    out = []
    for s in S:
        d = {}
        for x in R[f'{m}_s{s}'][n][pt]['c']:
            a = d.setdefault(sub(x['case']), [0,0,0,0]); a[0]+=x['detected']; a[1]+=x['seizures']; a[2]+=x['false_alarms']; a[3]+=x['hours']
        out.append([ (d[c][0]/d[c][1] if k=='sens' else d[c][2]/d[c][3]) for c in sorted(d)])
    return 100*np.mean(out,0) if k=='sens' else np.mean(out,0)
def t(d):
    b = d[np.random.default_rng(0).integers(0,len(d),(10000,len(d)))].mean(1); z=d[np.abs(d)>1e-9]
    return '%+.1f [%+.1f,%+.1f] p=%.4f %d/%d'%(d.mean(),*np.percentile(b,[2.5,97.5]),wilcoxon(z).pvalue if len(z) else 1,(d>1e-9).sum(),(d<-1e-9).sum())
for pt in ('1FA/h','2FA/h'):
    for n in ('raw','ewma'):
        for m in M:
            q=[R[f'{m}_s{s}'][n][pt]['s'] for s in S]
            print(pt,n,m,'sens %.1f (%s) FA %.2f F1 %.1f macro %.1f lat %.0f zero %.1f'%(100*np.mean([x['sensitivity'] for x in q]),'/'.join('%.0f'%(100*x['sensitivity']) for x in q),np.mean([x['fa_per_hour'] for x in q]),100*np.mean([x['event_f1'] for x in q]),vec(m,n,pt).mean(),np.mean([x['median_latency_s'] for x in q]),(vec(m,n,pt)==0).sum()))
    for m in M: print(pt,'ewma-raw',m,t(vec(m,'ewma',pt)-vec(m,'raw',pt)))
    for n in ('raw','ewma'):
        for m in ('dtdgc','eegnet','deepconvnet','tcn'): print(pt,n,'Lite -',m,t(vec('v1_channel_conv',n,pt)-vec(m,n,pt)))
