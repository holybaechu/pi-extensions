# Fit per-call output tokens on single-call, no-thinking, no-text turns: output = a_cat + b*value_chars.
# Categories by tool and the timeout field form. Uses value chars (sum of string values) not JSON chars.
import sqlite3,json,collections,sys,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=db.execute("""select r.model,r.arm,r.source,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run
 join calls c on c.run=t.run and c.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0 and r.exp not like '%direct'""").fetchall()
def feat(tool,a):
    j=json.loads(a)
    if tool=='bash':
        t=j.get('timeout','ABSENT'); k='bash:'+('null' if t is None else 'absent' if t=='ABSENT' else 'num')
        body=j['command']
    elif tool=='codemode': k='codemode'; body=j.get('code','')
    else: k=tool; body=' '.join(str(v) for v in j.values())
    return k,body
def ols(X,y):
    # normal equations, small dims
    n=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)]; b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=A[i][i]
        for j in range(i,n): pass
        for r in range(n):
            if r!=i:
                f=A[r][i]/p
                for c in range(n): A[r][c]-=f*A[i][c]
                b[r]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
for model in ('opus','sonnet'):
    data=[]
    for m,arm,src,out,tool,a in rows:
        if m!=model: continue
        k,body=feat(tool,a)
        if len(body)>1500: continue  # keep short calls, where the char slope matters less
        data.append((arm+'/'+k,len(body),out))
    cats=sorted(set(d[0] for d in data))
    cnt=collections.Counter(d[0] for d in data)
    cats=[c for c in cats if cnt[c]>=15]
    X=[];y=[]
    for c,l,o in data:
        if c not in cats: continue
        X.append([1.0 if c==cc else 0.0 for cc in cats]+[l]); y.append(o)
    coef=ols(X,y)
    print(model,'chars/token slope ->',round(1/coef[-1],2),'chars per token')
    for c,v in zip(cats,coef): print('  %-28s n=%4d intercept=%.1f'%(c,cnt[c],v))
    # median residual view: median(out - l*slope) per cat
    for c in cats:
        res=[o-l*coef[-1] for cc,l,o in data if cc==c]
        print('  median frame %-22s %.1f'%(c,st.median(res)))
print('--- per-category slopes')
def fit1(pts):
    n=len(pts); mx=sum(p[0] for p in pts)/n; my=sum(p[1] for p in pts)/n
    sxx=sum((p[0]-mx)**2 for p in pts); sxy=sum((p[0]-mx)*(p[1]-my) for p in pts)
    b=sxy/sxx; return my-b*mx,b,mx
for model in ('opus','sonnet'):
    by=collections.defaultdict(list)
    for m,arm,src,out,tool,a in rows:
        if m!=model: continue
        k,body=feat(tool,a)
        if len(body)>1500: continue
        by[arm+'/'+k].append((len(body),out))
    for c,p in sorted(by.items()):
        if len(p)<15: continue
        a,b,mx=fit1(p)
        print(model,'%-24s n=%4d a=%.1f  chars/tok=%.2f meanlen=%.0f  pred@150=%.1f'%(c,len(p),a,1/b,mx,a+150*b))
