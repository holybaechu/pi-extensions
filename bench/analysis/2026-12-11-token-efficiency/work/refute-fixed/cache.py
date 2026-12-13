import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in c.execute("select id,exp,model,arm,source,cost,c_input+c_output+c_read+c_write+c_warm,c_input,n_warm from runs")}
bad=0
for k,v in runs.items():
    if abs(v[4]-v[5])>1e-6: bad+=1
print('cost!=sum',bad)
T=collections.defaultdict(list)
for r in c.execute("select run,idx,input,output,cache_read,cache_write,model_ms,ts from turns order by run,idx"): T[r[0]].append(r)
gaps=collections.Counter(); later=collections.Counter(); ex=[]
t0=collections.defaultdict(list)
for run,ts in T.items():
    e,m,a,s=runs[run][:4]
    t0[(m,a,s)].append((ts[0][4],ts[0][2]+ts[0][4]+ts[0][5]))
    for i in range(1,len(ts)):
        prev=ts[i-1]; p=prev[2]+prev[4]+prev[5]
        later[(m,s)]+=1
        if ts[i][4] < p-50:
            gaps[(m,s,a)]+=1; ex.append((run,m,a,s,i,ts[i][4],p,ts[i][5]))
print(dict(later)); print(dict(gaps))
for x in ex: print(x)
for k in sorted(t0):
    v=t0[k]; print(k,len(v),sum(a for a,b in v)/len(v),sum(b for a,b in v)/len(v), min(a for a,b in v),max(a for a,b in v))
