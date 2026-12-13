import sqlite3,re
from collections import defaultdict,Counter
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
q="""select r.id,r.model,r.source,r.arm,r.task,c.turn,c.tool,c.cmd,c.result_chars,c.truncated,r.turns from calls c join runs r on r.id=c.run
where r.exp like 'confirm-%-stock-pi' and r.source!='automationbench'"""
def kind(tool,cmd):
  c=cmd or ''
  if tool=='read': return 'view1'
  if re.search(r'pdftotext|docx|xlsx|openpyxl|zipfile|unzip|\.eml|strings ',c): return 'docconv'
  if re.search(r'\b(mvn|gradle|pytest|go test|go build|cargo|npm|pnpm|yarn|ruff|tox|make|npx|tsc|vitest|jest)\b',c): return 'buildtest'
  if re.search(r'git (diff|show|log)',c): return 'git'
  if re.search(r'\bfor\b|xargs|-exec|find .*cat|cat [^|;&]*\*|head -n? ?\d+ [^|;&]*\*|tail [^|;&]*\*',c): return 'multifile'
  if re.search(r'\b(find|ls|tree)\b',c) and not re.search(r'\b(cat|sed|head)\b',c): return 'listing'
  if re.search(r'\b(cat|sed -n|head|tail|nl|awk)\b',c): return 'view1'
  if re.search(r'\b(grep|rg)\b',c): return 'search'
  return 'other'
agg=defaultdict(lambda:[0,0,0])
for rid,m,s,a,t,turn,tool,cmd,rc,tr,nt in db.execute(q):
  k=kind(tool,cmd)
  big = (rc or 0)>10240 if a!='candidate' else bool(tr)
  if big:
    x=agg[(m,s[:3],a,k)]; x[0]+=1; x[1]+=rc or 0
for key in sorted(agg): print(key, agg[key][:2])
