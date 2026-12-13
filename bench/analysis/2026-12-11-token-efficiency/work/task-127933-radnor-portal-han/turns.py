import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
ids=[int(x) for x in sys.argv[1:]]
for rid in ids:
    r=db.execute("select model,arm,status,cost,turns,t_output,t_write,t_read from runs where id=?",(rid,)).fetchone()
    print('#####',rid,r)
    for t in db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars from turns where run=? order by idx",(rid,)):
        print(' T%d out=%d cw=%d cr=%d $%.4f th=%d tx=%d'%t)
        for c in db.execute("select idx,tool,arg_chars,result_chars,is_error,truncated,substr(replace(coalesce(cmd,args_json),char(10),' / '),1,260) from calls where run=? and turn=? order by idx",(rid,t[0])):
            print('    c%d %s args=%d res=%d err=%s trunc=%s | %s'%c)
