import sqlite3,sys,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ids=[int(x) for x in sys.argv[1:]]
for r in ids:
    m,arm,st,cost,turns=db.execute("select model,arm,status,cost,turns from runs where id=?",(r,)).fetchone()
    print(f"### run {r} {m} {arm} {st} ${cost:.4f} turns {turns}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,c_output,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(r,)):
        print(f" T{t[0]} out{t[1]} cw{t[2]} cr{t[3]} ${t[4]:.4f} (out${t[5]:.4f}) th{t[6]} tx{t[7]} call{t[8]}")
        for c in db.execute("select idx,tool,cmd,args_json,arg_chars,result_chars,is_error,truncated from calls where run=? and turn=? order by idx",(r,t[0])):
            cmd=(c[2] or c[3] or '').replace('\n',' | ')
            print(f"   C{c[0]} {c[1]} arg{c[4]} res{c[5]} err{c[6]} tr{c[7]} :: {cmd[:300]}")
