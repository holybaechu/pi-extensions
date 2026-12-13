import sqlite3,statistics as st
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.id,r.model,r.arm,r.task,r.rep,r.status,r.agent_sec,r.cost,
(select coalesce(sum(model_ms),0) from turns t where t.run=r.id)/1000.0,
(select coalesce(sum(tool_ms),0) from calls k where k.run=r.id)/1000.0, r.turns
from runs r where exp like 'confirm-%-stock-pi' and source='swe-rebench'"""
rows=c.execute(q).fetchall()
for m in ['opus','sonnet']:
  for a in ['candidate','default','codemode']:
    R=[r for r in rows if r[1]==m and r[2]==a]
    big=sorted(R,key=lambda r:-r[6])[:3]
    print(m,a,len(R),'agent %.0f model %.0f tool %.0f med %.0f'%(st.mean(r[6] for r in R),st.mean(r[8] for r in R),st.mean(r[9] for r in R),st.median(r[6] for r in R)))
    print('  top', [(r[0],r[3][:12],r[5],round(r[6]),round(r[8]),round(r[9]),r[10]) for r in big])
    R2=[r for r in R if r[6]<3000]
    print('  excl>3000: n=%d agent %.0f model %.0f tool %.0f'%(len(R2),st.mean(r[6] for r in R2),st.mean(r[8] for r in R2),st.mean(r[9] for r in R2)))
    # per task
    tasks=sorted(set(r[3] for r in R))
    print('  ', {t[:10]:round(st.mean(r[9] for r in R if r[3]==t)) for t in tasks})
