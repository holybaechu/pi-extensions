import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
model=sys.argv[1]
for rid,arm,exp,rep,st,cost in db.execute("select id,arm,exp,rep,status,cost from runs where task='hr-5058' and model=? order by exp,arm,rep",(model,)).fetchall():
  print('########',rid,arm,'E2' if exp.endswith('direct') else 'E1',rep,st,round(cost,3))
  for t,i,tool,cmd,args,res in db.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)):
    c=(cmd or args or '').replace('\n',' ')
    print(f"  t{t}.{i} {tool[:40]} | {c[:260]}")
  fin=db.execute("select text from turns where run=? order by idx desc limit 1",(rid,)).fetchone()[0]
  print('  FINAL:',(fin or '')[:400].replace('\n',' '))
