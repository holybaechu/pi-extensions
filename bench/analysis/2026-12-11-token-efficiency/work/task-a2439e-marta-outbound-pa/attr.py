import sqlite3,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
rows=db.execute("select id,model,arm,rep,cost,turns,c_output,c_write,c_read,c_input,t_output,t_write,t_read,result_chars,thinking_chars,text_chars from runs where task like 'a2439e%' order by model,arm,rep").fetchall()
agg={}
for r in rows:
    id,m,a=r[0],r[1],r[2]
    po,pw,pr=P[m]
    turns=db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(id,)).fetchall()
    n=len(turns)
    # per turn: result of turn t is written at t+1 (approx cw[t+1] - output[t]... use cw[t+1]) and read n-(t+2) more times
    res=[]
    for t in range(n-1):
        cw=turns[t+1][2]
        later=n-(t+2)
        cost_res=cw*pw/1e6 + cw*later*pr/1e6
        rc=db.execute("select sum(result_chars) from calls where run=? and turn=?",(id,t)).fetchone()[0] or 0
        res.append((t,cw,rc,round(cost_res,4)))
    lst=res[0] # first call = listing
    finalw=[t for t in turns if t[1]>1500]
    print(id,m,a,r[3],f"cost {r[4]:.4f} turns {r[5]} out${r[6]:.4f} cw${r[7]:.4f} cr${r[8]:.4f} in${r[9]:.4f} outtok {r[10]} think {r[14]} text {r[15]}")
    print('   per-turn result cw/chars/$:',res)
    print('   T0 listing $', lst[3], f"{100*lst[3]/r[4]:.1f}%", ' write-turn outputs $', [round(t[1]*po/1e6,4) for t in finalw])
    agg.setdefault((m,a),[]).append((r[4],r[5],lst[3],sum(t[1] for t in finalw)*po/1e6))
for k,v in agg.items():
    print(k,'median cost',st.median(x[0] for x in v),'median turns',st.median(x[1] for x in v),'mean listing$',round(st.mean(x[2] for x in v),4),'mean write+final out$',round(st.mean(x[3] for x in v),4))
