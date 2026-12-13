import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
ids=[r[0] for r in db.execute("select id from runs where task like 'e75ffc%' and exp not like '%direct' order by model,arm,rep")]
for rid in ids:
    r=db.execute("select model,arm,rep,cost,turns,c_output,c_write,c_read,t_output,t_write,t_read,result_chars,thinking_chars,text_chars from runs where id=?",(rid,)).fetchone()
    print(f"\n## {rid} {r[0]} {r[1]} r{r[2]} ${r[3]:.4f} turns {r[4]} out ${r[5]:.4f} w ${r[6]:.4f} rd ${r[7]:.4f} | tok out {r[8]} w {r[9]} rd {r[10]} res {r[11]} think {r[12]} text {r[13]}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(rid,)):
        calls=db.execute("select tool,arg_chars,result_chars,is_error,truncated,substr(replace(cmd,char(10),' '),1,150) from calls where run=? and turn=? order by idx",(rid,t[0])).fetchall()
        cs=' || '.join(f"{c[0]} a{c[1]} r{c[2]}{' ERR' if c[3] else ''}{' TR' if c[4] else ''}: {c[5]}" for c in calls)
        print(f" t{t[0]} out{t[1]} w{t[2]} rd{t[3]} ${t[4]:.4f} th{t[5]} tx{t[6]} | {cs}")
