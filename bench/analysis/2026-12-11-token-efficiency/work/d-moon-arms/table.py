import sqlite3, statistics as st, sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=db.execute("select model,source,task,arm,cost,turns,status,id from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'").fetchall()
from collections import defaultdict
d=defaultdict(list)
for m,s,t,a,c,tu,stt,i in rows: d[(m,s,t,a)].append((c,tu,stt,i))
for m in ('opus','sonnet'):
  print('==',m)
  print('task src | cand$ def$ cm$ | r_def r_cm | turns c/d/m | solved c/d/m')
  for (mm,s,t,a) in sorted(k for k in d if k[0]==m and k[3]=='candidate'):
    v={}
    for arm in ('candidate','default','codemode'):
      x=d[(m,s,t,arm)]
      v[arm]=(st.median(c for c,*_ in x), st.median(tu for _,tu,*_ in x), sum(1 for *_,stt,_ in x if stt=='solved'), [i for *_,i in x])
    c,dd,cm=v['candidate'][0],v['default'][0],v['codemode'][0]
    print(f"{t[:28]:28} {s[:3]} | {c:.3f} {dd:.3f} {cm:.3f} | {c/dd:.2f} {c/cm:.2f} | {v['candidate'][1]:.0f}/{v['default'][1]:.0f}/{v['codemode'][1]:.0f} | {v['candidate'][2]}/{v['default'][2]}/{v['codemode'][2]} | ids c{v['candidate'][3]} d{v['default'][3]} m{v['codemode'][3]}")
