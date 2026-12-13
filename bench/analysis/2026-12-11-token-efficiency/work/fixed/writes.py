# decompose cache writes for turns>=1: write_t ~ a*out_{t-1} + b*resultchars_{t-1} + c ; also thinking vs non-thinking output
import sqlite3, collections
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
def solve(X,Y):
    # least squares normal equations, small k
    k=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(k)] for i in range(k)]; B=[sum(x[i]*y for x,y in zip(X,Y)) for i in range(k)]
    for i in range(k):
        p=A[i][i]
        for j in range(i+1,k):
            f=A[j][i]/p
            for m in range(k): A[j][m]-=f*A[i][m]
            B[j]-=f*B[i]
    s=[0]*k
    for i in reversed(range(k)): s[i]=(B[i]-sum(A[i][j]*s[j] for j in range(i+1,k)))/A[i][i]
    return s
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','automationbench'):
    for arm in ('candidate','default','codemode'):
        X=[];Y=[];tot=collections.Counter()
        for (rid,) in db.execute("select id from runs where model=? and source=? and arm=? and exp like '%stock-pi'",(model,src,arm)):
            T=db.execute("select idx,output,cache_write,thinking_chars,text_chars,call_chars,input from turns where run=? order by idx",(rid,)).fetchall()
            R=dict(db.execute("select turn,sum(result_chars) from calls where run=? group by turn",(rid,)).fetchall())
            for i in range(1,len(T)):
                p=T[i-1]; w=T[i][2]+T[i][6]
                rc=R.get(p[0],0) or 0
                X.append([p[1], rc, 1.0]); Y.append(w)
                tot['w']+=w; tot['out']+=p[1]; tot['rc']+=rc
            tot['w0']+=T[0][2]; tot['lastout']+=T[-1][1]
        a,b,c=solve(X,Y)
        print(model,src,arm,'n',len(X),'write/out-prev %.2f'%a,'tok per result char %.3f (%.2f c/t)'%(b,1/b if b else 0),'const %.0f'%c,
              '| share of later writes = prev output %.1f%%'%(100*tot['out']/tot['w']), 'turn0 write share %.1f%%'%(100*tot['w0']/(tot['w0']+tot['w'])))
