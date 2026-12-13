import sys,sqlite3,re,collections,random
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/docs')
import common
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
LISTCMD=re.compile(r'\b(find|ls|tree|du)\b')
random.seed(1)
for model in ['opus','sonnet']:
  arm='candidate'
  runs=c.execute("select id,turns,cost from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm)).fetchall()
  tot=sum(r[2] for r in runs)
  a=collections.Counter(); samp=[]
  for rid,turns,cost in runs:
    for t,cmd,res in c.execute("select turn,cmd,result from calls where run=?",(rid,)):
      if not res: continue
      lc=LISTCMD.search(cmd or '') is not None
      for l in res.split('\n'):
        if common.line_class(l)=='list':
          dot=l.strip().startswith(('./','/app'))
          k=common.char_cost(model,turns,t)*(len(l)+1)
          a[(lc,dot)]+=k
          if not lc and not dot: samp.append(l)
  print(model,{k:f"{v/tot*100:.2f}%" for k,v in a.items()})
  for l in random.sample(samp,25): print('   ',l[:120])
