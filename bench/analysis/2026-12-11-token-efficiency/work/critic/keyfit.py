import sqlite3,json
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
# check presence of timeout in args
for m in ['opus','sonnet']:
  for arm in ['candidate','default']:
    n=c.execute("select count(*), sum(args_json like '%\"timeout\"%') , sum(args_json like '%\"timeout\": null%' or args_json like '%\"timeout\":null%') from calls c join runs r on r.id=c.run where r.model=? and r.arm=? and c.tool='bash' and r.exp like 'confirm-%-stock-pi'",(m,arm)).fetchone()
    print(m,arm,'bash calls, with timeout key, null',n)
# regression: single-call turns, no thinking no text
def solve(X,y):
    k=len(X[0]); A=[[0.0]*k for _ in range(k)]; b=[0.0]*k
    for xi,yi in zip(X,y):
        for i in range(k):
            b[i]+=xi[i]*yi
            for j in range(k): A[i][j]+=xi[i]*xi[j]
    # gauss
    M=[A[i]+[b[i]] for i in range(k)]
    for i in range(k):
        p=max(range(i,k),key=lambda r:abs(M[r][i])); M[i],M[p]=M[p],M[i]
        for r in range(k):
            if r!=i:
                f=M[r][i]/M[i][i]
                for j in range(i,k+1): M[r][j]-=f*M[i][j]
    return [M[i][k]/M[i][i] for i in range(k)]
for m in ['opus','sonnet']:
    rows=c.execute("""select r.arm,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run join calls c on c.run=t.run and c.turn=t.idx
      where r.model=? and t.n_calls=1 and coalesce(t.thinking_chars,0)=0 and coalesce(t.text_chars,0)=0 and r.source in ('swe-rebench','shellbench') and r.exp like 'confirm-%-stock-pi'""",(m,)).fetchall()
    X=[];y=[];cnt={}
    tools=['bash','read','edit','write','codemode']
    for arm,out,tool,aj in rows:
        if tool not in tools: continue
        try: a=json.loads(aj)
        except: continue
        nk=len(a)
        # string content chars (values only)
        def L(v): return len(v) if isinstance(v,str) else len(json.dumps(v))
        ch=sum(L(v) for v in a.values())
        # dummy per tool, keys count, chars
        x=[1.0 if tool==t else 0.0 for t in tools]+[float(nk),ch/100.0]
        X.append(x);y.append(out);cnt[(tool,nk)]=cnt.get((tool,nk),0)+1
    print(m,len(y),cnt)
    # nk collinear with tool except read(1-3), edit; fit
    try:
        co=solve(X,y); print(' coef tools',dict(zip(tools,[round(v,1) for v in co[:5]])),'per key',round(co[5],1),'per100ch',round(co[6],1))
    except Exception as e: print(e)
