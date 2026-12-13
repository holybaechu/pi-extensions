import sqlite3,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.model,r.arm,r.source,count(*),avg(r.agent_sec),
 avg((select sum(model_ms) from turns t where t.run=r.id))/1000,
 avg((select sum(tool_ms) from calls k where k.run=r.id))/1000,
 avg(r.c_warm),avg(r.n_warm),avg(r.cost)
 from runs r where r.exp not like '%direct' and r.source!='automationbench' group by 1,2,3 order by 3,1,2"""
print("model arm source n agent_s model_s tool_s c_warm n_warm cost")
for r in c.execute(q): print(*[round(x,3) if isinstance(x,float) else x for x in r])
print("\nper task opus swe: agent_s/model_s/tool_s per arm (mean of 3)")
q2="""select r.task,r.arm,avg(r.agent_sec),avg((select sum(model_ms) from turns t where t.run=r.id))/1000,avg((select sum(tool_ms) from calls k where k.run=r.id))/1000, max((select max(tool_ms) from calls k where k.run=r.id))/1000, group_concat(r.status='solved')
from runs r where model=? and source='swe-rebench' and exp not like '%direct' group by 1,2 order by 1,2"""
for m in ['opus','sonnet']:
  print(m)
  for r in c.execute(q2,(m,)): print(*[round(x) if isinstance(x,float) else x for x in r])
