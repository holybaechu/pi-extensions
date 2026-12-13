import sqlite3,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/solves')
from deliv import deliverables
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for id,m,a,s in db.execute("select id,model,arm,status from runs where task like '79115d%' and exp not like '%direct' order by model,arm,rep"):
  ls=[]
  for n,t in deliverables(id).items():
    for l in t.split('\n'):
      if '4:05' in l: ls.append(l.strip()[:160])
  print(id,m,a,s,'|',' || '.join(ls[:3]))
