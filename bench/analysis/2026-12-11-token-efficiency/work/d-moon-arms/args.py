import sqlite3,re
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.id,r.model,r.source,r.arm,c.tool,c.cmd,c.arg_chars,r.cost from calls c join runs r on r.id=c.run
where r.exp like 'confirm-%-stock-pi' and r.source!='automationbench'"""
W=re.compile(r"<<\s*'?\w+'?|>\s*\S+\.(md|txt|json|csv|py|java|go|ts|rs)\b|tools\.(write|edit)\(|\.write\(|write_text")
agg=defaultdict(lambda:defaultdict(float)); runs=defaultdict(set)
for rid,m,s,a,tool,cmd,ac,cost in db.execute(q):
  k=(m,s[:3],a); runs[k].add(rid)
  w = tool in('write','edit') or bool(W.search(cmd or ''))
  agg[k]['w' if w else 'r']+=ac or 0
  agg[k]['n']+=1
  if not w: agg[k]['nr']+=1
for k in sorted(agg):
  n=len(runs[k]); x=agg[k]
  print(k, 'nonwrite arg chars/run %.0f'%(x['r']/n), 'write %.0f'%(x['w']/n), 'calls %.1f nonwrite calls %.1f'%(x['n']/n,x['nr']/n), 'nonwrite chars/call %.0f'%(x['r']/max(1,x['nr'])))
