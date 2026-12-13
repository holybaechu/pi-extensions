import sqlite3,collections
exec(open('ratio.py').read().split('for m in')[0])
rc=collections.defaultdict(int); nc=collections.Counter()
for run,turn,r in c.execute("select run,turn,result_chars from calls"): rc[(run,turn)]+=r; nc[(run,turn)]+=1
for m in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    X=[];y=[];prev={}
    rows=c.execute("select t.run,t.idx,t.output,t.cache_write,t.cache_read,t.input from turns t join runs r on r.id=t.run where r.model=? and r.source=? and r.arm='candidate' and r.exp like 'confirm-%-stock-pi' order by t.run,t.idx",(m,src)).fetchall()
    for i in range(1,len(rows)):
        a,b=rows[i-1],rows[i]
        if a[0]!=b[0]: continue
        if b[4] < a[3]+a[4]+a[5]-50: continue
        X.append([1,a[2],rc[(a[0],a[1])],nc[(a[0],a[1])]]); y.append(b[3])
    s=ols(X,y); print(m,src,len(y),'const %.0f out %.2f res tok/char %.3f per call %.0f'%tuple(s))
