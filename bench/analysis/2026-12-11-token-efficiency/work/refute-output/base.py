import sqlite3,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
# output share of cost per model/arm coding E1
for m in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    r=db.execute("select count(*),sum(cost),sum(c_output),sum(t_output),sum(c_warm) from runs where exp not like '%direct' and model=? and arm=? and source!='automationbench'",(m,arm)).fetchone()
    print(m,arm,r[0],'$/run %.3f out share %.1f%% outtok/run %d warm %.1f%%'%(r[1]/r[0],100*r[2]/r[1],r[3]/r[0],100*r[4]/r[1]))
# frame: turns no thinking, 1 call, by call_chars bucket
for m in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    rows=db.execute("select t.output,t.call_chars,t.n_calls,t.text_chars from turns t join runs r on r.id=t.run where r.exp not like '%direct' and r.model=? and r.arm=? and r.source!='automationbench' and t.thinking_chars=0 and t.n_calls=1 and t.text_chars=0",(m,arm)).fetchall()
    b=collections.defaultdict(list)
    for o,cc,nc,tx in rows:
      b[min(cc//50,6)].append(o)
    print(m,arm,len(rows),[(k*50,len(v),st.median(v)) for k,v in sorted(b.items())])
