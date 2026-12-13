import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
ids=db.execute("select id,model,arm,rep,cost,result_chars from runs where task like 'e75ffc%' and exp not like '%direct' order by model,arm,rep").fetchall()
for rid,m,a,rep,cost,rc in ids:
    seen=set(); tot=0; parts=[]
    for t,i,res in db.execute("select turn,idx,result from calls where run=? order by turn,idx",(rid,)):
        d=0
        for l in (res or '').split('\n'):
            s=l.strip()
            if len(s)<25: continue
            if s in seen: d+=len(l)+1
            seen.add(s)
        if d>200: parts.append(f"t{t}:{d}")
        tot+=d
    print(rid,m,a,rep,f"${cost:.4f}",'res',rc,'dupchars',tot,' '.join(parts))
