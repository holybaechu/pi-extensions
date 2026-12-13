import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
rc=collections.defaultdict(int)
for run,turn,r in c.execute("select run,turn,result_chars from calls"): rc[(run,turn)]+=r
agg=collections.defaultdict(lambda:[0,0,0,0])
for run,m,s,cost in c.execute("select id,model,source,cost from runs where exp like 'confirm-%-stock-pi' and arm='candidate' and source!='automationbench'"):
    T=c.execute("select idx,input+cache_read+cache_write from turns where run=? order by idx",(run,)).fetchall()
    N=len(T); w,r=P[m]; best=0
    for q in range(2,N):
        k=sum(rc[(run,t)] for t in range(0,q-1))/2.5  # results seen before request q-1
        S=T[q][1]-T[0][1]-k
        gain=(k*r*(N-q) - S*(w-r) - 0)/1e6   # reads saved on requests q..N-1; suffix rewritten at q (k not rewritten)
        best=max(best,gain)
    a=agg[(m,s)]; a[0]+=1;a[1]+=cost;a[2]+=best;a[3]+=best>0
for k,v in sorted(agg.items()): print(k,'oracle one-shot %.2f%% pays in %d/%d'%(100*v[2]/v[1],v[3],v[0]))
