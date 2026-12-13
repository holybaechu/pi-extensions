import sqlite3,statistics as S
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
rows=db.execute("select id,model,arm,status,cost,turns,c_output,c_write,c_read,t_output,t_write,t_read,result_chars,thinking_chars,text_chars from runs where task like '446234%' and exp not like '%direct' order by model,arm,rep").fetchall()
from collections import defaultdict
g=defaultdict(list)
for r in rows:
    id,model,arm=r[:3]
    po,pw,pr=P[model]
    nt=r[5]
    # per-call result cost estimate
    calls=db.execute("select turn,idx,result_chars,arg_chars,cmd,tool from calls where run=?",(id,)).fetchall()
    res_cost=0; desk=0; final_args=0
    for t,i,rc,ac,cmd,tool in calls:
        later=nt-1-t  # turns after this one
        c=(rc/2.4)*(pw+pr*max(later-1,0))/1e6
        res_cost+=c
    # write arg cost: output tokens of turns that write output files
    wt=0
    for t,o,tc,cc in db.execute("select idx,output,thinking_chars,call_chars from turns where run=?",(id,)):
        pass
    last=db.execute("select output,c_output from turns where run=? order by idx desc limit 1",(id,)).fetchone()
    print(id,model,arm,r[3],'$%.4f'%r[4],'turns',nt,'out$%.4f w$%.4f r$%.4f'%r[6:9],'outtok',r[9],'res_chars',r[12],'resCostEst$%.4f'%res_cost,'final-turn out$%.4f'%last[1])
    g[(model,arm)].append(r)
print()
for k,v in g.items():
    print(k,'median $%.4f'%S.median(x[4] for x in v),'turns',S.median(x[5] for x in v),'solved',sum(x[3]=='solved' for x in v),'outtok med',S.median(x[9] for x in v),'cw',S.median(x[10] for x in v),'cr',S.median(x[11] for x in v),'res',S.median(x[12] for x in v), 'out$ med %.4f w$ %.4f r$ %.4f'%(S.median(x[6] for x in v),S.median(x[7] for x in v),S.median(x[8] for x in v)))
