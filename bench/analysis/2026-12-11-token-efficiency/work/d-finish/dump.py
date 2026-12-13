# dump last tool turn + final message for every candidate run (for eyeballing)
import sqlite3, sys, json
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
src=sys.argv[1]; model=sys.argv[2]; arm=sys.argv[3] if len(sys.argv)>3 else 'candidate'
for (rid,task,st,exp) in c.execute("select id,task,status,exp from runs where arm=? and source=? and model=? order by task,rep",(arm,src,model)).fetchall():
    ts=c.execute("select idx,n_calls,text,thinking,output from turns where run=? order by idx",(rid,)).fetchall()
    fin=ts[-1]
    prev=[t for t in ts if t[1]>0][-1]
    print("="*100); print(rid,task[:30],st,exp[-6:],"turns",len(ts),"final out",fin[4],"textch",len(fin[2] or ''),"thinkch",len(fin[3] or ''))
    print("-- prev turn",prev[0],"text:",(prev[2] or '')[:300].replace('\n',' | '))
    for (cmd,res,ex,err) in c.execute("select cmd,result,exit_code,is_error from calls where run=? and turn=? order by idx",(rid,prev[0])):
        print("  CMD[%s,%s]:"%(ex,err),(cmd or '')[:400].replace('\n',' \n '))
        print("  RES:",(res or '')[-300:].replace('\n',' \n '))
    print("-- final think:",(fin[3] or '')[:300].replace('\n',' | '))
    print("-- final text:",(fin[2] or '')[:500].replace('\n',' | '))
