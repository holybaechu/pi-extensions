# cache misses: turn whose cache_read < 50% of previous turn's (cache_read+cache_write); loss=(expected read - actual read)*(w-r)
import sqlite3
from collections import defaultdict
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
runs={r[0]:r for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct'")}
prev={}; agg=defaultdict(lambda:[0,0.0,0,0.0]); gaps=[]
rows=c.execute("select t.run,t.idx,t.ts,t.cache_read,t.cache_write,t.model_ms from turns t order by run,idx").fetchall()
import datetime
def ts(s): return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
last={}
for run,idx,t,cr,cw,mm in rows:
    if run not in runs: continue
    m,arm,src,cost=runs[run][1:]
    if run in last:
        pcr,pcw,pt=last[run]
        exp=pcr+pcw
        tool=c.execute("select coalesce(sum(tool_ms),0),coalesce(max(tool_ms),0) from calls where run=? and turn=?",(run,idx-1)).fetchone()
        if exp>2000 and cr<0.5*exp:
            loss=(exp-cr)*(P[m][0]-P[m][1])/1e6
            a=agg[(m,src,arm)]; a[0]+=1; a[1]+=loss
            gaps.append((m,arm,src,run,idx,tool[1]//1000,round(loss,4)))
    last[run]=(cr,cw,t)
for r in runs.values(): agg[(r[1],r[3],r[2])][2]+=1; agg[(r[1],r[3],r[2])][3]+=r[4]
for k in sorted(agg):
    a=agg[k]; print(k,'misses',a[0],'loss $/run',round(a[1]/a[2],4),'pct',round(100*a[1]/a[3],2))
print('misses detail (model arm src run turn prev_call_max_s loss)')
for g in gaps: print(g)
