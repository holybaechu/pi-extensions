import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(5e-6,0.2e-6),'sonnet':(2.5e-6,0.1e-6)}
K={'swe-rebench':2.6,'shellbench':2.25}
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench'")}
N=dict(c.execute("select run,count(*) from turns group by run"))
agg=collections.defaultdict(lambda:[0,0,0,0])
for run,turn,rc in c.execute("select run,turn,result_chars from calls"):
    if run not in runs: continue
    m,a,s,cost=runs[run]; w,r=PR[m]; t=rc/K[s]
    agg[(m,a,s)][0]+=t*w; agg[(m,a,s)][1]+=t*r*max(N[run]-turn-2,0)
for rid,(m,a,s,cost) in runs.items(): agg[(m,a,s)][2]+=cost; agg[(m,a,s)][3]+=1
for k,v in sorted(agg.items()): print(k,v[3],'write%',round(100*v[0]/v[2],1),'read%',round(100*v[1]/v[2],1),'total%',round(100*(v[0]+v[1])/v[2],1),'readshare',round(v[1]/(v[0]+v[1]),2))
