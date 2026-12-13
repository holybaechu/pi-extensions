import sqlite3,sys,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ids=[int(x) for x in sys.argv[1:]]
for r in ids:
    run=db.execute("select model,arm,status,cost,turns,t_output,t_write,t_read,c_output,c_write,c_read from runs where id=?",(r,)).fetchone()
    print(f"=== RUN {r} {run}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars from turns where run=? order by idx",(r,)):
        print(f" T{t[0]} out{t[1]} cw{t[2]} cr{t[3]} ${t[4]:.4f} th{t[5]} tx{t[6]}")
        for c in db.execute("select idx,tool,cmd,args_json,arg_chars,result_chars,is_error,exit_code,truncated,result from calls where run=? and turn=? order by idx",(r,t[0])):
            cmd=c[2] or c[3] or ''
            cmd=cmd.replace('\n',' | ')[:260]
            res=(c[9] or '')[-200:].replace('\n',' | ')
            print(f"   C{c[0]} {c[1]} a{c[4]} r{c[5]} err{c[6]} ex{c[7]} tr{c[8]} :: {cmd}")
            print(f"      => {res}")
