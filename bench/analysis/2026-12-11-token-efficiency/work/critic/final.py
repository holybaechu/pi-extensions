import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.model,r.source,r.arm,count(*),sum(r.cost),
 sum((select t.cost from turns t where t.run=r.id and t.idx=(select max(idx) from turns where run=r.id) and t.n_calls=0)),
 sum((select count(*) from turns t where t.run=r.id and t.idx=(select max(idx) from turns where run=r.id) and t.n_calls=0))
 from runs r where r.exp like 'confirm-%-stock-pi' group by 1,2,3 order by 1,2,3"""
for m,s,a,n,tot,fin,nf in c.execute(q):
    print(m,s,a,n,round(tot,3),'final%%=%.1f'%(100*(fin or 0)/tot),'runs ending toolfree',nf)
