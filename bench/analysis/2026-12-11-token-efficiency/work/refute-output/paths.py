import sqlite3,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
pr=re.compile(r'[\w.\-]*/[\w./\-]{10,}')
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);n=len(runs);rep=0
    for rid,_ in runs:
      seen=set()
      for (cmd,) in db.execute("select cmd from calls where run=? and tool='bash' order by turn,idx",(rid,)):
        # exclude heredoc bodies
        c=re.split(r'<<',cmd or '')[0]
        for p in pr.findall(c):
          if len(p)>=12 and p in seen: rep+=len(p)
          seen.add(p)
    print(m,src[:5],arm[:5],'repeat path chars/run %d = %.2f%% (output price only)'%(rep/n,100*rep*0.41*P[m]/cost))
