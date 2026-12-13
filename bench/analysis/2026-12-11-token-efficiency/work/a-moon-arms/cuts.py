import sqlite3,re
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
M=re.compile(r'\n\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^\]]*\]\n')
rows=db.execute("""select r.model,r.source,r.task,r.id,c.turn,c.idx,c.result,c.cmd,r.cost from calls c join runs r on r.id=c.run
 where r.arm='candidate' and r.exp like 'confirm-%-stock-pi' and r.source!='automationbench' and c.result like '%omitted. Full output%'""").fetchall()
agg=defaultdict(lambda:[0,0,0,0.0])
under=[]
for m,s,t,rid,tu,ix,res,cmd,cost in rows:
  mm=M.search(res)
  if not mm: continue
  om=int(mm.group(1)); shown=res[:mm.start()]+res[mm.end():]
  b=len(shown.encode()); nl=shown.count('\n')+1
  est=b+om*(b/nl)
  k=(m,s); agg[k][0]+=1
  if est<10240:
    agg[k][1]+=1; agg[k][3]+=est-b; under.append((m,s[:3],t[:8],rid,tu,om,b,int(est),cmd[:90].replace('\n',' ')))
print(dict(agg))
for u in under: print(u)
