# Within-tool marginal tokens per emitted key: turn-level OLS with one count column per tool (absorbs tool name, strictness,
# and per-tool frame), plus total emitted keys, total key-name chars and value chars. Keys vary within direct MCP tools
# (optional params omitted, non-strict). No-thinking, no-text turns, all arms, both models pooled and per model.
import sqlite3,json,collections,random
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
turns={}
for run,idx,out,model in db.execute("select t.run,t.idx,t.output,r.model from turns t join runs r on r.id=t.run where t.thinking_chars=0 and t.text_chars=0 and t.n_calls>0"):
    turns[(run,idx)]=[model,out,[]]
for run,turn,tool,a in db.execute("select run,turn,tool,args_json from calls"):
    if (run,turn) in turns: turns[(run,turn)][2].append((tool,json.loads(a) if a else {}))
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
        if abs(M[i][i])<1e-9: M[i][i]=1e-9
        for r in range(n):
            if r!=i:
                f=M[r][i]/M[i][i]
                for c in range(i,n+1): M[r][c]-=f*M[i][c]
    return [M[i][n]/M[i][i] for i in range(n)]
for model in ('opus','sonnet','both'):
    data=[(calls,out) for (m,out,calls) in turns.values() if (model=='both' or m==model) and calls and sum(vals(j) for _,j in calls)<4000]
    tools=sorted({t for calls,_ in data for t,_ in calls})
    def f(calls):
        v=[0.0]*len(tools)
        for t,_ in calls: v[tools.index(t)]+=1
        return v+[1.0,sum(nk(j) for _,j in calls),sum(knc(j) for _,j in calls),sum(vals(j) for _,j in calls)]
    def fit(d):
        X=[f(c) for c,_ in d]; y=[o for _,o in d]; n=len(X[0])
        A=[[sum(r[i]*r[j] for r in X) for j in range(n)] for i in range(n)]
        for i in range(n): A[i][i]+=1e-6
        b=[sum(r[i]*yy for r,yy in zip(X,y)) for i in range(n)]
        return solve(A,b)
    c=fit(data)
    random.seed(3); bs=[]
    for _ in range(100):
        bs.append(fit([random.choice(data) for _ in data]))
    k=sorted(x[-3]+7*x[-2] for x in bs)
    print(model,'turns',len(data),'key=%.1f keynamechar=%.2f valuechar=%.3f -> a 7-char key costs %.1f tok (boot 10/50/90 %.1f/%.1f/%.1f)'%(c[-3],c[-2],c[-1],c[-3]+7*c[-2],k[10],k[50],k[90]))
    for t in ('bash','codemode','read','write'):
        if t in tools: print('    per-call const',t,'%.1f'%(c[tools.index(t)]+c[len(tools)]))
