import sqlite3
from collections import defaultdict
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
for db in ['heldout','edge3']:
    c=sqlite3.connect(f'D:/Projects/epsilon/.audit/edge3/{db}.db')
    agg=defaultdict(lambda:[0,0.0,0,set()])
    for model,arm,n in c.execute("select model,arm,count(*) from runs where source='swe-rebench' and exp not like '%direct%' group by model,arm"):
        agg[(model,arm)][2]=n
    for rid,model,arm,task in c.execute("select id,model,arm,task from runs where source='swe-rebench' and exp not like '%direct%'"):
        T=c.execute("select idx,cache_read,cache_write,input from turns where run=? order by idx",(rid,)).fetchall()
        for i in range(1,len(T)):
            prev=T[i-1][1]+T[i-1][2]
            if T[i][1]<0.5*prev and prev>3000:
                lost=prev-T[i][1]; a=agg[(model,arm)]; a[0]+=1; a[1]+=lost*(P[model][0]-P[model][1])/1e6; a[3].add(task[:12])
    for k,v in sorted(agg.items()):
        cost=c.execute("select avg(cost+c_warm*?) from runs where model=? and arm=? and source='swe-rebench' and exp not like '%direct%'",(1 if db=='heldout' else 0,)+k).fetchone()[0]
        print(db,k,'misses',v[0],'$/run %.4f'%(v[1]/v[2]),'%% %.1f'%(100*v[1]/v[2]/cost),sorted(v[3]))
