import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
print("runs with warm calls:")
for r in c.execute("select model,arm,task,id,n_warm,round(c_warm,4),round(cost,3),round(agent_sec) from runs where n_warm>0 order by model,arm"): print(r)
print("\nturn after a turn whose max tool_ms > 240s: cache_read, cache_write, input of next turn")
q="""select r.model,r.arm,r.id,t.idx,(select max(tool_ms) from calls k where k.run=t.run and k.turn=t.idx)/1000 as mx, n.cache_read,n.cache_write,n.input,round(n.cost,4)
from turns t join turns n on n.run=t.run and n.idx=t.idx+1 join runs r on r.id=t.run
where (select max(tool_ms) from calls k where k.run=t.run and k.turn=t.idx)>240000 order by mx desc"""
for r in c.execute(q): print(r)
