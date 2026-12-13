import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
rows=db.execute("select id,model,arm,status,cost,turns,t_output,t_write,t_read,result_chars,thinking_chars from runs where task like '39f287%' and exp not like '%direct' order by model,arm,rep").fetchall()
for id,model,arm,st,cost,nt,to,tw,tr,rc,th in rows:
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,cost,c_output from turns where run=? order by idx",(id,)).fetchall()
    C=db.execute("select turn,idx,result_chars,arg_chars,cmd from calls where run=? order by turn,idx",(id,)).fetchall()
    n=len(T)
    # result tokens: next turn cache_write minus this turn output (approx)
    res_cost=0;rtok_tot=0;ratio=[]
    for i in range(n-1):
        rch=sum(c[2] for c in C if c[0]==T[i][0])
        rt=max(T[i+1][2]-T[i][1],0)
        if rch>500: ratio.append(rch/max(rt,1))
        later=n-1-i
        res_cost+=rt*pw/1e6+rt*pr/1e6*(later-1)
        rtok_tot+=rt
    # writing turn = turn with max output
    wi=max(range(n),key=lambda i:T[i][1])
    write_out=T[wi][1]*po/1e6
    final_out=T[-1][1]*po/1e6
    print(f"{id:4} {model:6} {arm:9} {st:8} ${cost:.4f} t{nt} out{to} cw{tw} cr{tr} res_ch{rc} | result-cost ${res_cost:.4f} ({res_cost/cost:.0%}) rtok {rtok_tot} ch/tok {sum(ratio)/max(len(ratio),1):.2f} | write-turn out ${write_out:.4f} ({write_out/cost:.0%}) final ${final_out:.4f} ({final_out/cost:.0%}) out-total ${to*po/1e6:.4f}")
