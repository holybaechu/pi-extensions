import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for rid in map(int,sys.argv[1:]):
    model,cost=db.execute("select model,cost from runs where id=?",(rid,)).fetchone()
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(rid,)).fetchall()
    n=len(T); print(f"run {rid} {model} cost {cost:.4f}")
    tot=0
    for i,(idx,out,cw,cr,c) in enumerate(T):
        nxt=T[i+1][2] if i+1<n else 0
        later=n-(i+2) if i+1<n else 0
        ev=out*po/1e6 + nxt*pw/1e6 + nxt*later*pr/1e6
        rc=db.execute("select group_concat(result_chars||(case when truncated then 'T' else '' end),',') from calls where run=? and turn=?",(rid,idx)).fetchone()[0]
        print(f"  t{idx}: out {out} nextwrite {nxt} later {later} event ${ev:.4f} ({ev/cost*100:.1f}%) results {rc}")
        tot+=ev
    print("  sum",round(tot,4))
