import sqlite3
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
tot={}
for rid,m,arm,src,task,cost in c.execute("select id,model,arm,source,task,cost from runs"):
    ts=c.execute("select idx,cache_read,cache_write,input,cost from turns where run=? order by idx",(rid,)).fetchall()
    for a,b in zip(ts,ts[1:]):
        prev=a[1]+a[2]+a[3]
        if b[1] < 0.5*prev and prev>3000:
            mx=c.execute("select max(tool_ms) from calls where run=? and turn=?",(rid,a[0])).fetchone()[0]
            extra=(b[2]-(prev-b[1]))  # rough
            print(m,arm,src,task[:20],rid,'turn',b[0],'read',b[1],'prevctx',prev,'write',b[2],'max_tool_s',(mx or 0)//1000)
