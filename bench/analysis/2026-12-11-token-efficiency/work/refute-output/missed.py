import sqlite3,collections,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
wr=re.compile(r"cat\s*>\s*(\S+)\s*<<\s*-?\s*'?\"?(\w+)'?\"?\n(.*?)\n\2\b",re.S)
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);n=len(runs)
    tmp=0;other=0;wtool=0;same=collections.Counter();dup=0;dupch=0
    for rid,_ in runs:
      seen=set()
      for tool,cmd,aj in db.execute("select tool,cmd,args_json from calls where run=? order by turn,idx",(rid,)):
        c=cmd or ''
        if tool=='write':
          try: d=json.loads(aj); wtool+=len(d.get('content',''))
          except: pass
        for mm in wr.finditer(c):
          p=mm.group(1);L=len(mm.group(3))
          if p.startswith('/tmp') or re.search(r'(repro|test_|_test|check|verify|debug)',p.split('/')[-1]): tmp+=L
          else: other+=L
        # exact duplicate command
        if tool=='bash' and len(c)>40:
          if c in seen: dup+=1;dupch+=len(c)
          seen.add(c)
    f=0.41*P[m]/cost
    print(m,src[:5],arm[:5],'heredoc to tmp/test-like %d ch/run (%.1f%%) other %d ch/run (%.1f%%) write-tool %d ch/run; exact dup bash cmds %d (%.2f%%)'%(tmp/n,100*tmp*f,other/n,100*other*f,wtool/n,dup,100*dupch*f))
