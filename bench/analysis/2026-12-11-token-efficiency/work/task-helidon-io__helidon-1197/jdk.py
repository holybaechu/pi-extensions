import sqlite3,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs=db.execute("select id,model,arm,status,cost,turns from runs where task like 'helidon-io__helidon-1197%' and exp not like '%direct' order by model,arm,id").fetchall()
agg={}
for rid,model,arm,status,cost,turns in runs:
    calls=db.execute("select turn,idx,result,cmd,args_json from calls where run=? order by turn,idx",(rid,)).fetchall()
    tc={t:c for t,c in db.execute("select idx,cost from turns where run=?",(rid,))}
    first=None; ok=None
    for t,i,res,cmd,aj in calls:
        res=res or ''
        if 'release version 26 not supported' in res and first is None: first=t
        c=(cmd or aj or '')
        if first is not None and ok is None and t>first and 'mvn' in c and 'release version 26' not in res and 'COMPILATION ERROR' not in res and ('version.java=25' in c):
            ok=t
    if first is None: dead=0; extra=[]
    else:
        end = ok if ok is not None else max(tc)  # final turn = answer
        extra=[t for t in range(first+1,end)]
        dead=sum(tc[t] for t in extra)
    # final turn cost, git diff turns
    print(rid,model,arm,status,f"{cost:.4f}",turns,"first_fail",first,"fixed_at",ok,"extra_turns",extra,f"dead${dead:.4f}",f"{dead/cost*100:.1f}%")
    agg.setdefault((model,arm),[]).append((cost,turns,status,dead))
print()
for k,v in agg.items():
    print(k,"median cost",f"{st.median(x[0] for x in v):.4f}","median turns",st.median(x[1] for x in v),"solved",sum(x[2]=='solved' for x in v),"mean dead",f"{st.mean(x[3] for x in v):.4f}")
