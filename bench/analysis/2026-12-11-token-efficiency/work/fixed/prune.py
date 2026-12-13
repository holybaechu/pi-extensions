# break-even of removing old tool results mid-run (forces rewrite of everything after the first removed block)
# oracle: per run choose turn t (request index) and drop all results produced by turns < t-1 (keep the latest turn's results)
import sqlite3, collections, sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2),'sonnet':dict(o=10,w=2.5,r=.1)}
def run_turns(rid):
    T=db.execute("select idx,input+cache_read+cache_write,output from turns where run=? order by idx",(rid,)).fetchall()
    nc=dict(db.execute("select turn,count(*) from calls where run=? group by turn",(rid,)).fetchall())
    res=[]
    for i in range(len(T)-1):
        d=T[i+1][1]-T[i][1]-T[i][2]
        ov=min(max(d,0),100*max(1,nc.get(T[i][0],0)))
        res.append(max(d-ov,0))
    return T,res
def best(rid,model,keep=1,policy=None):
    pr=P[model]; T,res=run_turns(rid); n=len(T)
    bestv=(0,None)
    for t in range(2,n):           # prune before request t
        if policy is not None and t!=policy: continue
        removable=sum(res[:max(0,t-keep)])   # results of turns 0..t-1-keep (result j enters request j+1)
        if removable<=0: continue
        prompt=T[t][1]
        p0=T[0][1]
        rewrite=prompt-p0-removable        # everything after first removed block (approx: first result follows p0+out0)
        later=n-t                           # requests t..n-1 that no longer read removed tokens
        save=removable*pr['r']*later/1e6 - rewrite*(pr['w']-pr['r'])/1e6 - removable*0  # removed tokens at turn t were reads anyway
        if policy is not None or save>bestv[0]: bestv=(save,t,removable,rewrite,later)
    return bestv
for model in ('opus','sonnet'):
    for src in ('swe-rebench','shellbench'):
        for keep in (1,3):
            rows=db.execute("select id,cost from runs where model=? and source=? and arm='candidate' and exp like '%stock-pi'",(model,src)).fetchall()
            tot=sum(c for _,c in rows); s=0; npos=0; ex=[]
            for rid,c in rows:
                b=best(rid,model,keep)
                if b[0]>0: s+=b[0]; npos+=1; ex.append((rid,round(b[0],4),b[1:]))
            # fixed policy: prune at request 8
            pol=sum(best(rid,model,keep,policy=8)[0] for rid,_ in rows)
            print(model,src,'keep last',keep,'turns| oracle net saving $%.4f/run = %.2f%% of cost; runs where it pays %d/%d | fixed prune@8: %.2f%%'%(s/len(rows),100*s/tot,npos,len(rows),100*pol/tot), ex[:3])
print('--- drop result j once seen (at request j+2), rewrite only turn j+1 content; oracle per result, no refetch')
for model in ('opus','sonnet'):
    for src in ('swe-rebench','shellbench'):
        pr=P[model]
        rows=db.execute("select id,cost from runs where model=? and source=? and arm='candidate' and exp like '%stock-pi'",(model,src)).fetchall()
        tot=sum(c for _,c in rows); s=0; k=0; big=0
        for rid,c in rows:
            T,res=run_turns(rid); n=len(T)
            for j in range(len(res)):
                if j+2>=n: continue
                rewrite=T[j+1][2]+res[j+1] if j+1<len(res) else T[j+1][2]
                v=res[j]*pr['r']*(n-(j+2))/1e6 - rewrite*(pr['w']-pr['r'])/1e6
                if v>0: s+=v; k+=1
        print(model,src,'oracle saving %.2f%% of cost, %d results'%(100*s/tot,k))
print('--- drop thinking of turn j at request j+2 (earliest allowed), rewrite turn j+1 content; oracle per block')
for model in ('opus','sonnet'):
    for src in ('swe-rebench','shellbench'):
        pr=P[model]
        rows=db.execute("select id,cost from runs where model=? and source=? and arm='candidate' and exp like '%stock-pi'",(model,src)).fetchall()
        tot=sum(c for _,c in rows); s=0; k=0; allth=0
        for rid,c in rows:
            T,res=run_turns(rid); n=len(T)
            V=db.execute("select output-0.34*text_chars-0.39*call_chars from turns where run=? order by idx",(rid,)).fetchall()
            for j in range(n):
                th=max(V[j][0],0)
                if j+2>=n: continue
                allth+=th*pr['r']*(n-(j+2))/1e6
                rewrite=T[j+1][2]+(res[j+1] if j+1<len(res) else 0)
                v=th*pr['r']*(n-(j+2))/1e6-rewrite*(pr['w']-pr['r'])/1e6
                if v>0: s+=v; k+=1
        print(model,src,'oracle %.2f%% (%d blocks); all later reads of thinking from j+2 on = %.2f%%'%(100*s/tot,k,100*allth/tot))
