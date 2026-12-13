import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/heldout.db?mode=ro',uri=True)
def solve(A,b):
    n=len(A[0]);M=[[sum(r[i]*r[j] for r in A) for j in range(n)]+[sum(r[i]*y for r,y in zip(A,b))] for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda k:abs(M[k][i]));M[i],M[p]=M[p],M[i]
        for k in range(n):
            if k!=i:
                f=M[k][i]/M[i][i];M[k]=[x-f*y for x,y in zip(M[k],M[i])]
    return [M[i][n]/M[i][i] for i in range(n)]
for model in ('opus','sonnet'):
    rows=c.execute("select t.thinking_chars,t.call_chars,t.text_chars,t.n_calls,t.output from turns t join runs r on r.id=t.run where r.model=? and r.source='swe-rebench'",(model,)).fetchall()
    A=[[r[0],r[1],r[2],r[3]] for r in rows]; b=[r[4] for r in rows]
    x=solve(A,b); print(model,len(rows),'tok per char think,call,text; per call:',[round(v,3) for v in x])
    # thinking-free turns
    rows2=[r for r in rows if r[0]==0 and r[2]==0 and r[3]==1]
    import statistics as st
    print('  no-think single-call turns: median out/argchars', round(st.median([r[4]/r[1] for r in rows2]),3), 'median out-argchars/3', round(st.median([r[4]-r[1]/3 for r in rows2]),1),len(rows2))
