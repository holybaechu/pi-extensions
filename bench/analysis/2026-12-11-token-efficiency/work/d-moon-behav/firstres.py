import sys;sys.path.insert(0,'.')
from phases import *
import statistics as st
def corr(x,y):
    mx,my=st.mean(x),st.mean(y); sx=sum((a-mx)**2 for a in x)**.5; sy=sum((b-my)**2 for b in y)**.5
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/(sx*sy) if sx and sy else 0
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    X=[];Y=[];Z=[];S=[]
    for task in {runs[r]['task'] for r in runs if runs[r]['source']==src}:
        rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m and runs[r]['arm']!='codemode']
        a=[sum(c['rc'] or 0 for c in C.get((r,T[r][0]['idx']),[])) for r in rs]
        b=[runs[r]['cost'] for r in rs]
        ph=[phases(r) for r in rs]
        e=[p[0]['explore']+p[0]['repro'] for p in ph]
        rest=[runs[r]['cost']-sum(segcost(r)[0][:1]) for r in rs]
        za=lambda v:[(q-st.mean(v))/(st.pstdev(v) or 1) for q in v]
        X+=za(a); Y+=za(b); Z+=za(e); S+=za(rest)
    print(src,m,'n=%d corr(first result chars, run cost)=%.2f corr(first, explore cost)=%.2f corr(first, cost after turn0)=%.2f'%(len(X),corr(X,Y),corr(X,Z),corr(X,S)))
