import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for model in ['opus','sonnet']:
 for arm in ['candidate','default']:
  num=den=0; n=0
  for (rid,) in c.execute("select id from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm)).fetchall():
    ts={r[0]:r[1:] for r in c.execute("select idx,cache_write,output,input from turns where run=?",(rid,))}
    rc={}
    for t,ch in c.execute("select turn,sum(result_chars)+sum(arg_chars) from calls where run=? group by turn",(rid,)): rc[t]=ch
    for t in ts:
      if t==0 or t-1 not in rc: continue
      # write at turn t covers prev output + prev results (+ args counted in output)
      w=ts[t][0]+ts[t][2]; prevout=ts[t-1][1]
      res=rc[t-1]-0
      if res<3000: continue
      # results tokens ≈ w - prevout
      rt=w-prevout
      if rt<=0: continue
      num+=c.execute("select sum(result_chars) from calls where run=? and turn=?",(rid,t-1)).fetchone()[0]; den+=rt; n+=1
  print(model,arm,'chars/token results',num/den,n)
