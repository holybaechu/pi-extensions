# Item 3b: regressions of turn output on call text, both DBs.
# (A) candidate single-call turns with no thinking/text: output = a_form + b*command_chars (command chars <=1500), forms: timeout null / number / absent
# (B) key_fit2-style FE fit over all arms: output = sum tool FE + k*keys + v*value chars (no thinking/text turns)
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st, random
def solve(X,y):
    n=len(X[0]);A=[[0.0]*n for _ in range(n)];b=[0.0]*n
    for x,yy in zip(X,y):
        nz=[(i,v) for i,v in enumerate(x) if v]
        for i,vi in nz:
            b[i]+=vi*yy
            for j,vj in nz: A[i][j]+=vi*vj
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i]));A[i],A[p]=A[p],A[i];b[i],b[p]=b[p],b[i]
        if abs(A[i][i])<1e-9: return None
        for r in range(n):
            if r!=i and A[r][i]:
                f=A[r][i]/A[i][i]
                for j in range(i,n):A[r][j]-=f*A[i][j]
                b[r]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
def vchars(d): return sum(len(json.dumps(v))-(2 if isinstance(v,str) else 0) for v in d.values() if v is not None)
for w in ('cf','ho'):
    c=db(w)
    extra = " and r.exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')" if w=='cf' else ''
    extraB = ''  # (B) uses every experiment in the DB (cf: includes -direct, which identifies the per-key cost)
    rows=c.execute("""select r.model,r.arm,t.output,c.tool,c.args_json,t.run,t.idx from turns t join runs r on r.id=t.run
      join calls c on c.run=t.run and c.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0"""+extra).fetchall()
    for model in ('opus','sonnet'):
        data=[]
        for m,arm,out,tool,a,_,_ in rows:
            if m!=model or arm!='candidate' or tool!='bash': continue
            j=json.loads(a); t=j.get('timeout','ABSENT')
            f='null' if t is None else 'absent' if t=='ABSENT' else 'num'
            if len(j['command'])>1500: continue
            data.append((f,len(j['command']),out))
        forms=sorted(set(d[0] for d in data)); cnt=collections.Counter(d[0] for d in data)
        X=[[1.0 if d[0]==f else 0.0 for f in forms]+[d[1]] for d in data]; y=[d[2] for d in data]
        b=solve(X,y)
        print(w,model,'(A) single-call bash turns n=%d'%len(data),' '.join('%s:n=%d frame=%.1f'%(f,cnt[f],b[i]) for i,f in enumerate(forms)),'chars/tok=%.2f'%(1/b[-1]))
        # (B) FE fit across arms
        T=collections.defaultdict(list); OUT={}
        for (run,idx,out) in c.execute("select t.run,t.idx,t.output from turns t join runs r on r.id=t.run where t.thinking_chars=0 and t.text_chars=0 and t.n_calls>0 and r.model=?"+extraB,(model,)):
            OUT[(run,idx)]=out
        for run,turn,tool,a in c.execute("select c.run,c.turn,c.tool,c.args_json from calls c join runs r on r.id=c.run where r.model=?"+extraB,(model,)):
            if (run,turn) in OUT: T[(run,turn)].append((tool,json.loads(a)))
        keys=list(T); tools=sorted(collections.Counter(t for k in keys for t,_ in T[k]))
        def design(ks):
            X=[];y=[]
            for k in ks:
                x=[0.0]*(len(tools)+2)
                for t,d in T[k]:
                    d=d if isinstance(d,dict) else {}
                    x[tools.index(t)]+=1; x[-2]+=len(d); x[-1]+=vchars(d)
                X.append(x);y.append(OUT[k])
            return X,y
        X,y=design(keys); bb=solve(X,y)
        var=collections.defaultdict(set)
        for k in keys:
            for t,d in T[k]: var[t].add(len(d) if isinstance(d,dict) else -1)
        print(w,model,'   key-count variation:',{t:sorted(s) for t,s in var.items() if len(s)>1})
        if not bb: print(w,model,'(B) per-key not identified'); continue
        random.seed(3); bs=[]
        for _ in range(60):
            s=[random.choice(keys) for _ in keys]; r=solve(*design(s))
            if r: bs.append(r[-2])
        bs.sort()
        print(w,model,'(B) FE fit turns=%d per key %.1f (boot 10/50/90 %.1f/%.1f/%.1f) per value char %.3f'%(len(keys),bb[-2],bs[len(bs)//10],bs[len(bs)//2],bs[9*len(bs)//10],bb[-1]))
