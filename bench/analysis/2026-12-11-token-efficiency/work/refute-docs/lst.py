import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
CPT=2.2
pathre=re.compile(r'^(\./|/app/|data/|\.\./)?[\w .,&()\'#+@-]+(/[\w .,&()\'#+@-]+)+/?$')
def ispath(l):
    if l.startswith('=== ') or l.startswith('==> '): return False
    return bool(pathre.match(l)) and ('/' in l) and len(l)<250
def group(lines):
    d=collections.OrderedDict()
    for l in lines:
        if '/' in l.rstrip('/'):
            a,b=l.rstrip('/').rsplit('/',1)
        else: a,b='',l
        d.setdefault(a,[]).append(b)
    return '\n'.join(f"{k}/ ({len(v)}): "+', '.join(v) for k,v in d.items())
for model in ['opus','sonnet']:
 for arm in ['candidate','default','codemode']:
  runs=c.execute("select id,turns,cost from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm)).fetchall()
  tot=sum(r[2] for r in runs); n=len(runs)
  pc=pd=gc=0; plines=0; listcalls=0
  for rid,turns,cost in runs:
    for t,res in c.execute("select turn,result from calls where run=?",(rid,)):
      if not res: continue
      ls=res.split('\n'); pl=[l for l in ls if ispath(l)]
      if not pl: continue
      ch=sum(len(l)+1 for l in pl)
      # cost per char: write + reads on later turns
      k=(P[model][0]+P[model][1]*max(0,turns-t-2))/1e6/CPT
      pc+=ch; pd+=ch*k; plines+=len(pl)
      if len(pl)>0.6*len(ls) and len(pl)>20:
        listcalls+=1; g=group(pl); gc+=(ch-len(g))*k
  print(model,arm,n,f"pathlines/run {plines/n:.0f} chars/run {pc/n:.0f} $/run {pd/n:.4f} ({pd/tot*100:.1f}%) listing calls/run {listcalls/n:.2f} grouping saves {gc/n:.4f} ({gc/tot*100:.1f}%)")
