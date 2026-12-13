import sqlite3,collections,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
cdre=re.compile(r'^\s*cd\s+("[^"]*"|\'[^\']*\'|\S+)\s*(&&|;|\n)\s*')
anycd=re.compile(r'(^|&&|;|\n|\|\|)\s*cd\s+("[^"]*"|\'[^\']*\'|[^\s;&|]+)')
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);n=len(runs)
    tot=0;lead=0;chars=0;allc=0;tgt=collections.Counter();toroot=0;expo=0
    for rid,_ in runs:
      cwd=None
      t=db.execute("select text from system where run=? and section='cwd'",(rid,)).fetchone()
      cwd=t[0].replace('<cwd>','').replace('</cwd>','').strip() if t else None
      for tool,cmd,aj in db.execute("select tool,cmd,args_json from calls where run=?",(rid,)):
        if arm=='codemode':
          code=cmd or aj or ''
          for mm in anycd.finditer(code): allc+=1;chars+=len(mm.group(0))+4
          for x in re.findall(r'\b(export|source|activate)\b',code): expo+=1
          continue
        if tool!='bash': continue
        c=cmd or ''
        tot+=1
        mm=cdre.match(c)
        if mm:
          lead+=1;chars+=len(mm.group(0));
          if cwd and mm.group(1).strip('"\'').rstrip('/')==cwd.rstrip('/'): toroot+=1
        for x in re.findall(r'(^|&&|;)\s*(export|source)\s',c): expo+=1
    print(m,src,arm,'runs',n,'bash',tot,'leadcd',lead,'toroot',toroot,'cdchars/run %d'%(chars/n),'cost(out only) %.2f%%'%(100*chars*0.41*P[m]/cost),'export/source',expo,'cwd',cwd)
