import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def solve(A,b):
    n=len(A[0]);M=[[sum(r[i]*r[j] for r in A) for j in range(n)]+[sum(r[i]*y for r,y in zip(A,b))] for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda k:abs(M[k][i]));M[i],M[p]=M[p],M[i]
        for k in range(n):
            if k!=i:
                f=M[k][i]/M[i][i];M[k]=[x-f*y for x,y in zip(M[k],M[i])]
    return [M[i][n]/M[i][i] for i in range(n)]
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    rows=db.execute("""select t.thinking_chars,t.text_chars,t.call_chars,t.output from turns t join runs r on r.id=t.run
     where r.model=? and r.arm=? and r.source in ('swe-rebench','shellbench') and r.exp not like '%direct'""",(model,arm)).fetchall()
    A=[[th,tx,cc,1] for th,tx,cc,o in rows];b=[o for *_,o in rows]
    c=solve(A,b)
    pred=[sum(x*y for x,y in zip(a,c)) for a in A]
    ss=sum((p-y)**2 for p,y in zip(pred,b));st=sum((y-sum(b)/len(b))**2 for y in b)
    # zero-thinking turns share
    z=sum(1 for r in rows if r[0]==0); zo=sum(r[3] for r in rows if r[0]==0)
    print(model,arm,len(rows),'tok/char th=%.3f tx=%.3f call=%.3f const=%.1f R2=%.3f'%(*c,1-ss/st),'noThinkTurns',z,'out',sum(b), 'chars th/tx/cc',sum(r[0] for r in rows),sum(r[1] for r in rows),sum(r[2] for r in rows))
