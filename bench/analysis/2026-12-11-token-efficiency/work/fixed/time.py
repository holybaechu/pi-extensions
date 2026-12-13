# agent time split: model ms, tool ms, gaps; warm calls
import sqlite3, collections, statistics as st
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
for row in db.execute("""select r.model,r.source,r.arm,count(*),avg(r.agent_sec),
  avg((select sum(model_ms) from turns t where t.run=r.id))/1000.0,
  avg((select coalesce(sum(tool_ms),0) from calls c where c.run=r.id))/1000.0,
  avg((select coalesce(max(tool_ms),0) from calls c where c.run=r.id))/1000.0,
  sum(n_warm),sum(c_warm),avg(cost),
  sum((select count(*) from calls c where c.run=r.id and tool_ms>270000))
  from runs r where exp like '%stock-pi' group by 1,2,3"""):
    m,s,a,n,ag,mm,tm,mx,nw,cw,cost,long=row
    print(m,s,a,n,'agent %.0f model %.0f tool %.0f other %.0f maxcall %.0f | warms %d $%.4f/run (%.2f%% of cost) | calls>270s %d'%(ag,mm,tm,ag-mm-tm,mx,nw,cw/n,100*cw/n/cost,long))
