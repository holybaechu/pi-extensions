# Turn-level: output = sum_calls(tool FE) + a*keys + b*value_chars (+ c*keyname chars). No thinking, no text.
import sqlite3,json,collections,random
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def vchars(d): return sum(len(json.dumps(v))-(2 if isinstance(v,str) else 0) for v in d.values() if v is not None)
T=collections.defaultdict(list); OUT={}; MOD={}
for run,idx,model,out in c.execute("select t.run,t.idx,r.model,t.output from turns t join runs r on r.id=t.run where t.thinking_chars=0 and t.text_chars=0 and t.n_calls>0"):
    OUT[(run,idx)]=out; MOD[(run,idx)]=model
for run,turn,tool,a in c.execute("select run,turn,tool,args_json from calls"):
    if (run,turn) in OUT: T[(run,turn)].append((tool,json.loads(a)))
def solve(X,y):
    n=len(X[0]);A=[[0.0]*n for _ in range(n)];b=[0.0]*n
    for x,yy in zip(X,y):
        nz=[(i,v) for i,v in enumerate(x) if v]
        for i,vi in nz:
            b[i]+=vi*yy
            for j,vj in nz: A[i][j]+=vi*vj
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i]));A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
        if abs(A[i][i])<1e-12: return None
        for r in range(n):
            if r!=i and A[r][i]:
                f=A[r][i]/A[i][i]
                for j in range(i,n):A[r][j]-=f*A[i][j]
                b[r]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
for model in ('opus','sonnet'):
    keys=[k for k in T if MOD[k]==model]
    toolsN=collections.Counter(t for k in keys for t,_ in T[k])
    tools=sorted(toolsN)
    def design(ks, timeout_sep=False):
        X=[];y=[]
        for k in ks:
            x=[0.0]*(len(tools)+2)
            for t,d in T[k]:
                x[tools.index(t)]+=1; x[-2]+=len(d); x[-1]+=vchars(d)
            X.append(x);y.append(OUT[k])
        return X,y
    X,y=design(keys); b=solve(X,y)
    print(model,'turns',len(keys),'per key %.1f per char %.3f'%(b[-2],b[-1]))
    for t in ('bash','codemode','read','edit','write'):
        if t in tools: print('   FE',t,toolsN[t],'%.1f'%b[tools.index(t)], ' FE+keys(typ) %.1f'%(b[tools.index(t)]+b[-2]*{'bash':2,'codemode':1,'read':3,'edit':2,'write':2}[t]))
    # which tools give within-tool key variation
    var=collections.defaultdict(set)
    for k in keys:
        for t,d in T[k]: var[t].add(len(d))
    print('   tools with varying key counts:',{t:(sorted(s),toolsN[t]) for t,s in var.items() if len(s)>1})
    random.seed(2); bs=[]
    for _ in range(100):
        s=[random.choice(keys) for _ in keys]; Xs,ys=design(s); bb=solve(Xs,ys)
        if bb: bs.append(bb[-2])
    bs.sort(); print('   bootstrap per key 10/50/90 %.1f %.1f %.1f (n=%d)'%(bs[len(bs)//10],bs[len(bs)//2],bs[9*len(bs)//10],len(bs)))
