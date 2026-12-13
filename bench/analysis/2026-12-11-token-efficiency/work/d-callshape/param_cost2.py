# Marginal output tokens per emitted parameter key. Turn-level OLS over turns with no thinking and no text:
# output = t0 + c*n_calls + k*n_keys + b*value_chars + nm*tool_name_chars + s*[n_calls>1]
# Tools: everything (bash, codemode, read/write/edit, direct MCP). Bootstrap by run for intervals.
import sqlite3,json,collections,random
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
turns={}
for run,idx,out,model in db.execute("select t.run,t.idx,t.output,r.model from turns t join runs r on r.id=t.run where t.thinking_chars=0 and t.text_chars=0 and t.n_calls>0"):
    turns[(run,idx)]=[model,out,[]]
for run,turn,tool,a in db.execute("select run,turn,tool,args_json from calls"):
    if (run,turn) in turns: turns[(run,turn)][2].append((tool,a))
def vals(x):
    if isinstance(x,str): return len(x)
    if isinstance(x,dict): return sum(vals(v) for v in x.values())
    if isinstance(x,list): return sum(vals(v) for v in x)
    if x is None: return 0
    return len(json.dumps(x))
def nk(x):
    if isinstance(x,dict): return len(x)+sum(nk(v) for v in x.values())
    if isinstance(x,list): return sum(nk(v) for v in x)
    return 0
def knc(x):
    if isinstance(x,dict): return sum(len(k)+knc(v) for k,v in x.items())
    if isinstance(x,list): return sum(knc(v) for v in x)
    return 0
def solve(A,b):
    n=len(b); M=[row[:]+[bb] for row,bb in zip(A,b)]
    for i in range(n):
        piv=max(range(i,n),key=lambda r:abs(M[r][i])); M[i],M[piv]=M[piv],M[i]
        for r in range(n):
            if r!=i:
                f=M[r][i]/M[i][i]
                for c in range(i,n+1): M[r][c]-=f*M[i][c]
    return [M[i][n]/M[i][i] for i in range(n)]
NAMES=['t0','calls','keys','chars','namechars','codemode_calls','keynamechars']
def feats(calls):
    f=[1,0,0,0,0,0,0]
    for tool,a in calls:
        j=json.loads(a) if a else {}
        f[1]+=1; f[2]+=nk(j); f[3]+=vals(j); f[4]+=len(tool); f[5]+=tool=='codemode'; f[6]+=knc(j)
    return f
def fit(data):
    X=[d[0] for d in data]; y=[d[1] for d in data]; n=len(X[0])
    A=[[sum(r[i]*r[j] for r in X) for j in range(n)] for i in range(n)]; b=[sum(r[i]*yy for r,yy in zip(X,y)) for i in range(n)]
    return solve(A,b)
for model in ('opus','sonnet'):
    byrun=collections.defaultdict(list)
    for (run,idx),(m,out,calls) in turns.items():
        if m!=model or not calls: continue
        f=feats(calls)
        if f[3]>4000: continue
        byrun[run].append((f,out))
    data=[x for v in byrun.values() for x in v]
    c=fit(data)
    print(model,'turns',len(data),' '.join('%s=%.2f'%(n,v) for n,v in zip(NAMES,c)),' chars/token=%.2f'%(1/c[3]))
    random.seed(7); runs=list(byrun); ks=[]
    for _ in range(150):
        samp=[x for r in (random.choice(runs) for _ in runs) for x in byrun[r]]
        ks.append(fit(samp)[2])
    ks.sort(); print('   keys coef bootstrap 10/50/90: %.1f %.1f %.1f'%(ks[15],ks[75],ks[135]))
