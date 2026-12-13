# Own fit: per-call fixed output tokens by tool, single-call turns with no thinking and no text.
import sqlite3,json,collections,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def vchars(d):
    s=0
    for k,v in d.items():
        if isinstance(v,str): s+=len(json.dumps(v))-2
        elif v is None: pass
        else: s+=len(json.dumps(v))
    return s
rows=c.execute("""select r.model,r.arm,r.exp,k.tool,k.args_json,t.output from turns t join runs r on r.id=t.run
 join calls k on k.run=t.run and k.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0""").fetchall()
def ols(X,y):
    n=len(X[0]);A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)];b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i]));A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
        for r in range(n):
            if r!=i:
                f=A[r][i]/A[i][i]
                for j in range(i,n):A[r][j]-=f*A[i][j]
                b[r]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
groups=collections.defaultdict(list)
for model,arm,exp,tool,a,out in rows:
    d=json.loads(a); ch=vchars(d)
    key=(model, 'bash-null' if tool=='bash' and d.get('timeout',0) is None else ('bash-num' if tool=='bash' else tool))
    groups[key].append((ch,out,len(d)))
for lim in (300,1000):
  print('--- chars <',lim)
  for key in sorted(groups):
    g=[x for x in groups[key] if x[0]<lim]
    if len(g)<15: continue
    a,b=ols([[1,x[0]] for x in g],[x[1] for x in g])
    mn=min(x[1] for x in g)
    print(key,len(g),'intercept %.1f slope %.3f tok/char  min %d'%(a,b,mn))
