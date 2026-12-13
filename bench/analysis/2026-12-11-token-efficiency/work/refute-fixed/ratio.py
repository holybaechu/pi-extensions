import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def ols(X,y):
    n=len(X[0]);A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)];b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=A[i][i]
        for j in range(i+1,n):
            f=A[j][i]/p
            for k in range(n):A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    s=[0]*n
    for i in reversed(range(n)): s[i]=(b[i]-sum(A[i][k]*s[k] for k in range(i+1,n)))/A[i][i]
    return s
for m in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    X=[];y=[]
    for o,th,tx,cc in c.execute("select t.output,t.thinking_chars,t.text_chars,t.call_chars from turns t join runs r on r.id=t.run where r.model=? and r.source=? and r.arm='candidate' and r.exp like 'confirm-%-stock-pi'",(m,src)):
        X.append([1,th,tx,cc]);y.append(o)
    s=ols(X,y); print(m,src,len(y),'const %.0f thinkTokPerChar %.3f text %.3f call %.3f -> call chars/tok %.2f'%(s[0],s[1],s[2],s[3],1/s[3]))
