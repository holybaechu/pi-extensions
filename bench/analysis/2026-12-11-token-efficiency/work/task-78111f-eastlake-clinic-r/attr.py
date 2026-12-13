import sqlite3,sys
db=sqlite3.connect('C:/../D:/Projects/epsilon/.audit/edge3/edge3.db'.replace('C:/../',''))
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
rows=db.execute("select id,model,arm,status,cost,turns from runs where task like '78111f%' and exp not like '%direct' order by model,arm,rep").fetchall()
for id,model,arm,st,cost,nt in rows:
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(id,)).fetchall()
    n=len(T)
    out=[]
    for i,(idx,o,cw,cr,c) in enumerate(T):
        # tokens added by this turn = next turn's cache_write (output + results)
        add = T[i+1][2] if i+1<n else 0
        later = n-(i+2) if i+1<n else 0
        a = o*po/1e6 + add*pw/1e6 + add*later*pr/1e6
        calls=db.execute("select cat,result_chars,arg_chars from calls where run=? and turn=?",(id,idx)).fetchall()
        out.append(f"t{idx}:{a:.4f}(o{o},+{add},r{sum(x[1] for x in calls)})")
    print(id,model,arm,st,f"{cost:.4f}",' '.join(out))
