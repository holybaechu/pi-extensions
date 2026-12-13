import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def ev(run,i):
    model,cost=db.execute("select model,cost from runs where id=?",(run,)).fetchone()
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read from turns where run=? order by idx",(run,)).fetchall()
    n=len(T)
    out=T[i][1]*po/1e6; ctx=T[i][3]*pr/1e6
    rt=max(T[i+1][2]-T[i][1],0) if i+1<n else 0
    res=rt*pw/1e6+rt*pr/1e6*max(n-i-2,0)
    # output tokens of call itself also written/reread later
    outlater=T[i][1]*pw/1e6*0+T[i][1]*pr/1e6*max(n-i-2,0)
    tot=out+res+outlater
    print(f"run {run} turn {i}: out {T[i][1]}tok ${out:.4f}, result ~{rt}tok write+reads ${res:.4f}, ctx re-read ${ctx:.4f} | event(no ctx) ${tot:.4f} ({tot/cost:.1%}) with ctx ${tot+ctx:.4f} ({(tot+ctx)/cost:.1%})")
for r,i in [(30,1),(30,3),(30,4),(30,5),(30,7),(113,5),(196,5),(365,3),(282,3),(365,2),(282,2),(197,7),(114,5),(114,4),(28,1),(114,0),(29,1),(112,1),(198,1),(198,2),(364,1),(364,2),(448,4)]:
    ev(r,i)
