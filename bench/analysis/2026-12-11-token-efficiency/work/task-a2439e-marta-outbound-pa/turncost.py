import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def tc(run,t):
    m=db.execute("select model from runs where id=?",(run,)).fetchone()[0]; po,pw,pr=P[m]
    T=db.execute("select idx,output,cache_write from turns where run=? order by idx",(run,)).fetchall(); n=len(T)
    out=T[t][1]; cw=(T[t+1][2]) if t+1<n else 0
    later=n-(t+2)
    # cw at t+1 includes this turn's output (args+thinking/text) and results; full chain cost of the turn
    return round(out*po/1e6 + cw*pw/1e6 + cw*max(later,0)*pr/1e6,4), out, cw
cost={r:c for r,c in db.execute("select id,cost from runs where task like 'a2439e%'")}
tags={50:[4,5],133:[6,8,9],219:[3,4,5],49:[3,4],135:[3],218:[4],51:[3,6],134:[4],217:[4],386:[3],387:[3]}
for r,ts in tags.items():
    s=[tc(r,t) for t in ts]; tot=sum(x[0] for x in s)
    print(r,ts,s,'total',round(tot,4),f"{100*tot/cost[r]:.1f}%")
# final summary turn cost per run
for r in sorted(cost):
    n=db.execute("select max(idx) from turns where run=?",(r,)).fetchone()[0]
    o,cw,txt=db.execute("select output,cache_write,text_chars from turns where run=? and idx=?",(r,n)).fetchone()
    m=db.execute("select model from runs where id=?",(r,)).fetchone()[0]; po=P[m][0]
    w=tc(r,n-1)
    print('final',r,m,'out',o,'$',round(o*po/1e6,4),'txtchars',txt,'| write turn',w, f"write+final {100*(w[0]+o*po/1e6)/cost[r]:.0f}%")
