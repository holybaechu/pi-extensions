import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for m in ['opus','sonnet']:
  for s in ['swe-rebench','shellbench']:
    o,w,r=P[m]
    runs=c.execute("select id,cost from runs where model=? and source=? and arm='candidate' and exp like 'confirm-%-stock-pi'",(m,s)).fetchall()
    tot=sum(x[1] for x in runs); it=0; th=0
    for rid,_ in runs:
        ts=c.execute("select idx,n_calls,text_chars,thinking_chars from turns where run=? order by idx",(rid,)).fetchall()
        n=len(ts)
        for i,(idx,nc,tc,thc) in enumerate(ts):
            later=n-1-i
            carry=(w + r*later)/1e6
            if nc>0 and tc: it+= (tc/3.5)*(o/1e6+carry)
            if thc: th+=(thc/3.5)*(o/1e6+0.9*carry)
    print(m,s,'interim text %.2f%%'%(100*it/tot),'thinking(chars/3.5) %.1f%%'%(100*th/tot))
