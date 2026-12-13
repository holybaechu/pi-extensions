import sqlite3,json,random
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def ols(X,y):
    k=len(X[0]); M=[[0.0]*(k+1) for _ in range(k)]
    for xi,yi in zip(X,y):
        for i in range(k):
            M[i][k]+=xi[i]*yi
            for j in range(k): M[i][j]+=xi[i]*xi[j]
    for i in range(k):
        p=max(range(i,k),key=lambda r:abs(M[r][i])); M[i],M[p]=M[p],M[i]
        for r in range(k):
            if r!=i:
                f=M[r][i]/M[i][i]
                for j in range(i,k+1): M[r][j]-=f*M[i][j]
    return [M[i][k]/M[i][i] for i in range(k)]
for m in ['opus','sonnet']:
    rows=c.execute("""select r.arm,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run join calls c on c.run=t.run and c.turn=t.idx
      where r.model=? and t.n_calls=1 and coalesce(t.thinking_chars,0)=0 and coalesce(t.text_chars,0)=0 and r.exp like 'confirm-%-stock-pi' and c.tool in ('bash','codemode')""",(m,)).fetchall()
    data=[]
    for arm,out,tool,aj in rows:
        a=json.loads(aj)
        main=a.get('command') if tool=='bash' else a.get('code')
        data.append((tool,out,len(main),'timeout' in a and a['timeout'] is not None))
    def fit(d):
        X=[[1.0 if t=='bash' else 0.0,1.0 if t=='codemode' else 0.0, ch/100] for t,o,ch,_ in d]; y=[o for _,o,_,_ in d]
        return ols(X,y)
    co=fit(data)
    bs=[]
    for _ in range(300):
        s=[random.choice(data) for _ in data]; f=fit(s); bs.append(f[0]-f[1])
    bs.sort()
    print(m,'n',len(data),'bash int',round(co[0],1),'codemode int',round(co[1],1),'per100ch',round(co[2],1),'gap',round(co[0]-co[1],1),'CI',round(bs[7],1),round(bs[-8],1))
    # within bash: number vs null timeout
    d2=[x for x in data if x[0]=='bash']
    X=[[1.0,1.0 if num else 0.0,ch/100] for t,o,ch,num in d2]; y=[o for t,o,ch,num in d2]
    print('  bash numeric-timeout extra',round(ols(X,y)[1],1), 'n numeric',sum(x[3] for x in d2))
