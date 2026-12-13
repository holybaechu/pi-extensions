import sqlite3,collections,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);n=len(runs);tot=0;dup=0;dupres=0
    for rid,_ in runs:
      seen=set();resl=set()
      for tool,cmd,aj,res in db.execute("select tool,cmd,args_json,result from calls where run=? order by turn,idx",(rid,)):
        text=cmd if cmd else aj or ''
        if tool=='edit' or tool=='write':
          try:
            d=json.loads(aj); text='\n'.join([d.get('content','')]+[e['oldText']+'\n'+e['newText'] for e in d.get('edits',[])])
          except: pass
        for L in text.split('\n'):
          s=L.strip()
          if len(s)<25: continue
          tot+=len(L)
          if s in seen: dup+=len(L)
          elif s in resl: dupres+=len(L)
        for L in text.split('\n'):
          if len(L.strip())>=25: seen.add(L.strip())
        for L in (res or '').split('\n'):
          s=L.strip()
          s=re.sub(r'^\d+[:\t-]\s*','',s).strip()
          if len(s)>=25: resl.add(s)
    f=0.41*P[m]/cost
    print(m,src[:5],arm[:5],'long-line arg chars/run %d; re-emitted from own earlier args %d/run (%.2f%%); copied from results %d/run (%.2f%%)'%(tot/n,dup/n,100*dup*f,dupres/n,100*dupres*f))
