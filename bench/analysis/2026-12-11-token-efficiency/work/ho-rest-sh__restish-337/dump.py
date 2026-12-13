import sqlite3,sys,json
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
ids=[int(x) for x in sys.argv[1:]]
for rid in ids:
    r=db.execute("select id,model,arm,rep,status,cost,turns,c_output,c_write,c_read,c_warm,c_input from runs where id=?",(rid,)).fetchone()
    print("=====",r)
    for t in db.execute("select idx,cost,c_output,c_write,c_read,output,cache_write,thinking_chars,text_chars,call_chars,thinking,text from turns where run=? order by idx",(rid,)):
        print(f"-- T{t[0]} ${t[1]:.4f} out${t[2]:.4f} w${t[3]:.4f} r${t[4]:.4f} otok{t[5]} wtok{t[6]} th{t[7]} tx{t[8]} cc{t[9]}")
        if t[11]: print("   TEXT:",t[11][:300].replace("\n"," "))
        for c in db.execute("select idx,tool,cmd,args_json,result_chars,tool_ms,is_error,result from calls where run=? and turn=? order by idx",(rid,t[0])):
            cmd=c[2] or c[3]
            print(f"   C{c[0]} {c[1]} args{len(c[3] or '')} res{c[4]} {c[5]}ms err{c[6]}")
            print("     $",(cmd or '')[:700].replace("\n","\n       "))
            print("     >",(c[7] or '')[:250].replace("\n","\n       "))
