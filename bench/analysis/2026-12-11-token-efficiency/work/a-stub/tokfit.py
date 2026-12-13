import sqlite3,json
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def ols(X,y):
    # normal equations small
    n=len(X[0]); A=[[sum(r[i]*r[j] for r in X) for j in range(n)] for i in range(n)]; b=[sum(r[i]*yy for r,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=A[i][i]
        for j in range(i+1,n):
            f=A[j][i]/p
            for k in range(n): A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    x=[0]*n
    for i in reversed(range(n)): x[i]=(b[i]-sum(A[i][k]*x[k] for k in range(i+1,n)))/A[i][i]
    return x
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    rows=c.execute("""select t.output,t.thinking_chars,t.text_chars,(select sum(length(args_json)) from calls k where k.run=t.run and k.turn=t.idx) a
      from turns t join runs r on r.id=t.run where r.model=? and r.arm=? and r.source in ('swe-rebench','shellbench') and t.n_calls>=1""",(model,arm)).fetchall()
    rows=[r for r in rows if r[3]]
    X=[[1,r[3],r[1],r[2]] for r in rows]; y=[r[0] for r in rows]
    co=ols(X,y)
    big=[r for r in rows if r[3]>2500 and r[1]<50]
    rat=sorted(r[0]/r[3] for r in big)
    print(model,arm,len(rows),'coef(int,args,think,text)',[round(v,3) for v in co],'big&nothink n',len(big),'ratio q10/50',rat[len(rat)//10] if rat else None,rat[len(rat)//2] if rat else None)
