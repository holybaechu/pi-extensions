import sqlite3,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    a=collections.Counter();cost=sum(c for _,c in runs)
    for rid,_ in runs:
      for o,cc,nc,tx,thc in db.execute("select output,call_chars,n_calls,text_chars,thinking_chars from turns where run=?",(rid,)):
        e={'frame':65*nc,'args':0.41*cc,('final' if nc==0 else 'interim'):0.38*tx}
        s=sum(e.values())
        if thc>0: e['think']=max(o-s,0)
        a['out']+=o;a['calls']+=nc;a['argch']+=cc
        for k,v in e.items(): a[k]+=v
    n=len(runs)
    print(m,src[:5],arm[:5],'$%.3f'%(cost/n),' '.join('%s %d'%(k,a[k]/n) for k in ('out','calls','argch','args','frame','think','final','interim')))
