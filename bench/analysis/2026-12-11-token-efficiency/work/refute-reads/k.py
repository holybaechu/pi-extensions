import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs=c.execute("select id,model,arm,source from runs where exp not like '%direct'").fetchall()
res=collections.defaultdict(lambda:collections.defaultdict(int))
for r in c.execute("select run,turn,sum(result_chars),sum(arg_chars) from calls group by run,turn"): res[r[0]][r[1]]=(r[2],r[3])
T=collections.defaultdict(dict)
for r in c.execute("select run,idx,output,cache_write,thinking_chars,text_chars,call_chars from turns"): T[r[0]][r[1]]=r[2:]
agg=collections.defaultdict(lambda:[0,0,0,0])
for rid,m,a,s in runs:
    tt=T[rid]
    for i in tt:
        if i+1 not in tt: continue
        rc=res[rid].get(i,(0,0))[0]
        if rc<3000: continue
        cw=tt[i+1][1]; out=tt[i][0]
        x=cw-out  # result tokens approx (assistant msg ~ output tokens)
        k=(m,a,s)
        agg[k][0]+=rc; agg[k][1]+=x; agg[k][2]+=1
for k,v in sorted(agg.items()): print(k,v[2],'chars/tok',round(v[0]/v[1],2))
