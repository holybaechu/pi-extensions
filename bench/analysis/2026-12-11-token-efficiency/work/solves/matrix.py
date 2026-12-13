import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q=db.execute
for m in ['opus','sonnet']:
  print('==',m)
  tasks=[r[0] for r in q("select distinct task from runs where model=? and exp like 'confirm-%-stock-pi' and source!='automationbench' order by source,task",(m,))]
  for t in tasks:
    row=[]
    for a in ['candidate','default','codemode']:
      rs=q("select rep,status,cost from runs where model=? and task=? and arm=? and exp not like '%direct' order by rep",(m,t,a)).fetchall()
      row.append(''.join('S' if s=='solved' else '.' for _,s,_ in rs)+' %.2f'%(sum(c for *_,c in rs)/len(rs)))
    src=q("select source from runs where task=? limit 1",(t,)).fetchone()[0][:5]
    print(f"{src} {t[:45]:45s} "+' | '.join(row))
