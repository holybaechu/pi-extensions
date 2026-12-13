import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
for id,model,arm,cost in db.execute("select id,model,arm,cost from runs where task like '7a1d9e%' and exp not like '%direct' order by model,arm,rep").fetchall():
    p=P[model]
    nt=db.execute("select count(*) from turns where run=?",(id,)).fetchone()[0]
    C=db.execute("select turn,idx,result from calls where run=? order by turn,idx",(id,)).fetchall()
    seen=set(); out=[]
    for t,i,res in C:
        dup=0
        for ln in res.splitlines():
            s=ln.strip()
            if len(s)<30: continue
            if s in seen: dup+=len(ln)+1
            seen.add(s)
        if dup>200:
            tok=dup/2.4; c=tok*(p['w']+p['r']*max(nt-t-2,0))/1e6
            out.append(f"t{t}.{i}:{dup}ch ${c:.4f} ({c/cost*100:.1f}%)")
    print(id,model,arm,out)
