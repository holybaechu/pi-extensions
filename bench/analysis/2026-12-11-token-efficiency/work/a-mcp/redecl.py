import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
import statistics as st
for m in ['opus','sonnet']:
    b,a,_=tpc(m)
    for arm in ['candidate','direct','default']:
        res=[];res2=[];t0r=[];t0w=[]
        for r in runs(m,arm):
            T=turns(r['id']);C=calls(r['id'])
            if len(T)<3: continue
            rc=collections.Counter()
            for c in C: rc[c['turn']]+=c['result_chars'] or 0
            res.append(T[1]['cache_write']+T[1]['input']-T[0]['output']-b*rc[0])
            res2.append(T[2]['cache_write']+T[2]['input']-T[1]['output']-b*rc[1])
            t0r.append(T[0]['cache_read']); t0w.append(T[0]['cache_write']+T[0]['input'])
        print(m,arm,len(res),'turn1 resid median %.0f'%st.median(res),'turn2 resid %.0f'%st.median(res2),'t0 read',collections.Counter(t0r).most_common(3),'t0 write med',st.median(t0w))
