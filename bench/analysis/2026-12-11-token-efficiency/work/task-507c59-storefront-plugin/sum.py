import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ids=[39,122,205,37,123,206,38,121,207,291,374,457,289,375,458,290,373,459]
for r in ids:
    run=db.execute("select model,arm,rep,cost,turns,c_output,c_read,c_write,t_output,t_write,t_read,result_chars,thinking_chars,text_chars,system_chars,tools_chars from runs where id=?",(r,)).fetchone()
    print(f"\n### run {r} {run[0]} {run[1]} r{run[2]} ${run[3]:.4f} turns {run[4]} out${run[5]:.4f} rd${run[6]:.4f} wr${run[7]:.4f} outtok {run[8]} wrtok {run[9]} rdtok {run[10]} res {run[11]} think {run[12]} text {run[13]} sys {run[14]} tools {run[15]}")
    for t in db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(r,)):
        print(f" T{t[0]} out {t[1]} cw {t[2]} cr {t[3]} ${t[4]:.4f} th {t[5]} tx {t[6]} callch {t[7]}")
        for c in db.execute("select idx,tool,arg_chars,result_chars,is_error,exit_code,truncated,substr(replace(cmd,char(10),' | '),1,%d) from calls where run=? and turn=? order by idx"%int(sys.argv[1]),(r,t[0])):
            print(f"    C{c[0]} {c[1]} arg {c[2]} res {c[3]} err {c[4]} exit {c[5]} trunc {c[6]} :: {c[7]}")
