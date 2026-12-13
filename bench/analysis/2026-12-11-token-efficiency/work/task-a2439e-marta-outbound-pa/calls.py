import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ids=[int(x) for x in sys.argv[1:]]
for id in ids:
    m,a,rep,cost,st=db.execute("select model,arm,rep,cost,status from runs where id=?",(id,)).fetchone()
    print(f"##### {id} {m} {a} r{rep} ${cost:.4f}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(id,)):
        print(f" T{t[0]} out{t[1]} cw{t[2]} cr{t[3]} ${t[4]:.4f} think{t[5]} text{t[6]} callch{t[7]}")
        for c in db.execute("select idx,tool,arg_chars,result_chars,is_error,truncated,substr(cmd,1,700),exports from (select *, (instr(result,'exports/')>0) exports from calls) where run=? and turn=? order by idx",(id,t[0])):
            print(f"   C{c[0]} {c[1]} arg{c[2]} res{c[3]} err{c[4]} tr{c[5]} exportsSeen{c[7]} :: {c[6]!r}")
