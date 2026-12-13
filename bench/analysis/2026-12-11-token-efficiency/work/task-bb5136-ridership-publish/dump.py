import sqlite3,sys,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ids=[int(x) for x in sys.argv[1:]]
for r in ids:
    run=db.execute("select model,arm,rep,status,cost,turns,t_output,t_write,t_read,c_output,c_write,c_read,result_chars,thinking_chars from runs where id=?",(r,)).fetchone()
    print(f"### run {r} {run}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,c_output,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(r,)):
        print(f" T{t[0]} out={t[1]} cw={t[2]} cr={t[3]} ${t[4]:.4f} think={t[6]} text={t[7]} args={t[8]}")
        for c in db.execute("select idx,tool,cmd,args_json,result_chars,is_error,exit_code,truncated from calls where run=? and turn=? order by idx",(r,t[0])):
            cmd=(c[2] or c[3] or '').replace('\n','\n')
            print(f"   C{c[0]} {c[1]} res={c[4]} err={c[5]} ex={c[6]} tr={c[7]} :: {cmd[:260]}")
