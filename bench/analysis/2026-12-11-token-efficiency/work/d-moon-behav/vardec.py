import sys;sys.path.insert(0,'.')
from phases import *
import statistics as st
# within task x model (all arms, solved and unsolved): covariance of each phase cost with total cost -> share of within-task variance
G=collections.defaultdict(list)
for r in runs:
    ph,kinds,f,l=phases(r)
    seg,pre=segcost(r)
    d=dict(ph)
    d2={'explore':ph['explore']+ph['repro'],'fix':ph['fix'],'mid':ph['mid_look']+ph['mid_check'],'post':sum(v for k,v in ph.items() if k.startswith('post')),'final':ph['final'],'prefix':ph['prefix']}
    d2['tot']=sum(seg)+pre
    # first two turns: result chars & cost of their segments
    d2['first2']=sum(seg[:2])
    G[(runs[r]['model'],runs[r]['source'])].append((runs[r]['task'],runs[r]['arm'],d2))
for key in sorted(G):
    rows=G[key]; cov=collections.Counter(); var=0
    for task in {x[0] for x in rows}:
        R=[x[2] for x in rows if x[0]==task and x[1]=='candidate']
        if len(R)<2: continue
        mt=st.mean(r['tot'] for r in R)
        for k in ['explore','fix','mid','post','final','prefix','first2']:
            mk=st.mean(r[k] for r in R)
            cov[k]+=sum((r[k]-mk)*(r['tot']-mt) for r in R)
        var+=sum((r['tot']-mt)**2 for r in R)
    print(key,'candidate within-task var share:',' '.join('%s %.0f%%'%(k,100*cov[k]/var) for k in ['explore','fix','mid','post','final','prefix','first2']),' within-task sd/mean %.0f%%'%0)
