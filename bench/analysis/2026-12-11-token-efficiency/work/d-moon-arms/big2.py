import sqlite3,re,sys
sys.path.insert(0,'.')
from big import kind
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.id,r.model,r.arm,r.task,c.turn,c.tool,c.cmd,c.result_chars,c.truncated from calls c join runs r on r.id=c.run
where r.exp like 'confirm-%-stock-pi' and r.source='shellbench' and r.model=? order by r.task,r.arm,r.id,c.turn"""
for rid,m,a,t,turn,tool,cmd,rc,tr in db.execute(q,(sys.argv[1],)):
  if (a!='candidate' and rc>10240) or (a=='candidate' and tr):
    print(t[:6],a[:4],rid,turn,kind(tool,cmd),rc,(cmd or '').replace('\n',' ')[:110])
