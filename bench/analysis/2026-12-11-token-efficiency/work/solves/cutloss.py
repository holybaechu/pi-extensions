# For ShellBench runs: files named in a command whose output was cut, whose content was never seen elsewhere (coverage<0.5)
import sqlite3,json,re,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
cv=json.load(open('coverage.json'))
CUT=re.compile(r'\[\.\.\. [^\]]*omitted\. Full output|\[Showing [^\]]*Full output|truncated',re.I)
tot=collections.Counter(); rows=[]
for id,m,a,t,s in db.execute("select id,model,arm,task,status from runs where source='shellbench' and exp not like '%direct'"):
  cov=cv[str(id)]['cov']
  cuts=[(tu,cmd or args or '',res) for tu,cmd,args,res in db.execute("select turn,cmd,args_json,result from calls where run=?",(id,)) if res and CUT.search(res)]
  tot[(m,a,'runs')]+=1
  if cuts: tot[(m,a,'runs_with_cut')]+=1
  tot[(m,a,'cuts')]+=len(cuts)
  lost=set()
  for tu,c,res in cuts:
    for f,(frac,nc,nr,nd) in cov.items():
      base=f.split('/')[-1]
      dirn=f.rsplit('/',1)[0] if '/' in f else ''
      # file named, or its dir globbed in the cut command
      if (base in c or (dirn and (dirn+'/*' in c or dirn+'/' in c and '*' in c))) and nd>=1 and frac is not None and frac<0.5:
        lost.add(f)
  if lost:
    tot[(m,a,'runs_with_lost_file')]+=1
    rows.append((id,m,a,t[:8],s,len(cuts),sorted(lost)[:6],len(lost)))
for m in ('opus','sonnet'):
  for a in ('candidate','default','codemode'):
    print(m,a,{k[2]:v for k,v in tot.items() if k[0]==m and k[1]==a})
for r in rows: print(r)
