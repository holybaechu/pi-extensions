import sqlite3,statistics as st,math
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
d=defaultdict(list)
for m,s,t,a,c,tu,so,i in db.execute("select model,source,task,arm,cost,turns,status,id from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'"):
  d[(m,s,t,a)].append((c,tu,so=='solved',i))
for m in ('opus','sonnet'):
  tot=defaultdict(lambda:[0,0,0]); sol=defaultdict(lambda:defaultdict(int))
  for s in ('swe-rebench','shellbench'):
    for t in sorted({k[2] for k in d if k[0]==m and k[1]==s}):
      c=[d[(m,s,t,a)] for a in ('candidate','default','codemode')]
      md=[st.median(x[0] for x in g) for g in c]
      n=[len(g) for g in c]
      sv=[sum(x[2] for x in g) for g in c]
      for a,v in zip(('c','d','x'),sv): sol[s][a]+=v
      print(m,s[:3],t[:12],n,' '.join(f'{x:.3f}' for x in md), f'{md[0]/md[1]:.2f} {md[0]/md[2]:.2f}', sv, [st.median(x[1] for x in g) for g in c])
  print(m,dict({k:dict(v) for k,v in sol.items()}))
