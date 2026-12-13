# turn-0 prompt tokens vs variable sections; fit tokens = a + b*varchars per arm
import sqlite3, collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
rows=db.execute("""select r.id,r.model,r.arm,r.source,r.exp,t.input+t.cache_read+t.cache_write,
 coalesce((select length(text) from system s where s.run=r.id and section='project_context'),0),
 (select length(text) from system s where s.run=r.id and section='user' and seq=1),
 (select sum(length(text)) from system s where s.run=r.id and seq=0 and section not in ('toolsAdded','project_context'))
 from runs r join turns t on t.run=r.id and t.idx=0 where r.exp like '%stock-pi'""").fetchall()
by=collections.defaultdict(list)
for r in rows: by[(r[2])].append(r)
for arm,L in by.items():
    xs=[r[6]+r[7] for r in L]; ys=[r[5] for r in L]
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); a=my-b*mx
    res=max(abs(y-(a+b*x)) for x,y in zip(xs,ys))
    print(arm, 'n',n,'const tok %.0f'%a,'tok/char %.3f (chars/tok %.2f)'%(b,1/b),'max resid %.0f'%res, 'syschars', set(r[8] for r in L))
