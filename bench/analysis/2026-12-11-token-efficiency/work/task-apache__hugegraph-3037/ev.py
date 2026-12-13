import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
ev=[(21,3),(21,6),(21,8),(21,11),(21,12),(21,13),(21,14),(21,15),(21,19),(104,3),(104,6),(104,14),(104,15),(104,19),(104,20),(104,21),(104,23),(104,10),(104,11),(104,12),(187,2),
(20,9),(20,10),(20,12),(103,8),(189,7),(189,8),(19,10),(105,12),(105,13),(105,14),(105,15),(105,16),(105,17),(105,18),(105,20),(188,7),(188,8),(188,9),(188,10),(188,15),(188,16),(188,23),
(273,2),(273,7),(273,8),(356,1),(439,1),(439,5),(439,6),(271,1),(271,7),(357,5),(441,7),(441,8),(355,5),(440,2)]
for rid,t in ev:
    m,=db.execute("select model from runs where id=?",(rid,)).fetchone()
    po,pw,pr=P[m]
    nt=db.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
    o,cw,cr,c=db.execute("select output,cache_write,cache_read,cost from turns where run=? and idx=?",(rid,t)).fetchone()
    rc,ac,ms=db.execute("select sum(result_chars),sum(arg_chars),sum(tool_ms) from calls where run=? and turn=?",(rid,t)).fetchone()
    rtok=(rc or 0)/2.4; atok=(ac or 0)/2.4
    later=max(nt-t-2,0)
    # own turn cost + result write + later reads of result+args
    nxt=db.execute("select cache_write from turns where run=? and idx=?",(rid,t+1)).fetchone()
    resw = (nxt[0] if nxt else rtok)*pw/1e6
    reads=(rtok+atok+o*0)*pr/1e6*later
    cmd=db.execute("select substr(coalesce(cmd,args_json),1,110) from calls where run=? and turn=? order by idx",(rid,t)).fetchall()
    print(f"{rid} t{t} turn${c:.4f} out{o} res{rc}ch nextwrite${resw:.4f} laterreads${reads:.4f} sum${c+resw+reads:.4f} {ms/1000 if ms else 0:.0f}s | {cmd[0][0].replace(chr(10),' ') if cmd else ''}")
