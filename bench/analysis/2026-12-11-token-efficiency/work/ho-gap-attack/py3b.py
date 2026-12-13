import sqlite3,re
c=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for rid,model,arm,task,turn,cmd,res,ac in c.execute("select r.id,r.model,r.arm,r.task,k.turn,k.cmd,k.result,k.arg_chars from calls k join runs r on r.id=k.run where r.source='swe-rebench' and (k.result like '%python3: command not found%' or k.result like '%python3: not found%' or k.result like '%python: command not found%')"):
    t=c.execute("select output,c_output from turns where run=? and idx=?",(rid,turn)).fetchone()
    nxt=c.execute("select n_calls,(select group_concat(substr(cmd,1,60),' | ') from calls where run=? and turn=?) from turns where run=? and idx=?",(rid,turn+1,rid,turn+1)).fetchone()
    print(model,arm,task[:14],rid,turn,'argc',ac,'out',t, '| next:',(nxt[1] or '')[:120].replace('\n',' '))
