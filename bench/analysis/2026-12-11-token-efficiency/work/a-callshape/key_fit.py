# Within-tool identification of output tokens per emitted key: direct MCP tools whose calls vary in key count.
import sqlite3,json,collections,random
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def vchars(d):
    return sum(len(json.dumps(v))-(2 if isinstance(v,str) else 0) for v in d.values() if v is not None)
rows=c.execute("""select r.model,k.tool,k.args_json,t.output from turns t join runs r on r.id=t.run
 join calls k on k.run=t.run and k.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0 and k.tool like 'mcp__%'""").fetchall()
def ols(X,y):
    n=len(X[0]);A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)];b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i]));A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
        if abs(A[i][i])<1e-12: return None
        for r in range(n):
            if r!=i:
                f=A[r][i]/A[i][i]
                for j in range(i,n):A[r][j]-=f*A[i][j]
                b[r]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
for model in ('opus','sonnet'):
    R=[(t,json.loads(a),o) for m,t,a,o in rows if m==model]
    byt=collections.defaultdict(set)
    for t,d,o in R: byt[t].add(len(d))
    varying=[t for t,s in byt.items() if len(s)>1]
    R=[x for x in R if x[0] in varying]
    tools=sorted(varying)
    def design(sample):
        X=[];y=[]
        for t,d,o in sample:
            X.append([1.0 if t==tt else 0.0 for tt in tools]+[len(d), vchars(d), sum(len(k) for k in d)]);y.append(o)
        return X,y
    X,y=design(R); print(model,'n=%d tools=%d'%(len(R),len(tools)))
    # same without key-name chars
    X2=[x[:-1] for x in X]; b2=ols(X2,y); print('   without key-name col: per key %.1f per char %.3f'%(b2[-2],b2[-1]))
    bs=[]
    random.seed(1)
    for _ in range(200):
        s=[random.choice(R) for _ in R]; Xs,ys=design(s); Xs=[x[:-1] for x in Xs]
        bb=ols(Xs,ys)
        if bb: bs.append(bb[-2])
    bs.sort(); print('   bootstrap per key 10/50/90: %.1f %.1f %.1f'%(bs[20],bs[100],bs[180]))
