import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=0.2,i=4),'sonnet':dict(o=10,w=2.5,r=0.1,i=2)}
for id,model,arm,cost,st in db.execute("select id,model,arm,cost,status from runs where task like '7a1d9e%' and exp not like '%direct' order by model,arm,rep").fetchall():
    p=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,input,cost,n_calls,text_chars,thinking_chars from turns where run=? order by idx",(id,)).fetchall()
    C=db.execute("select turn,cat,tool,cmd,result_chars,arg_chars from calls where run=?",(id,)).fetchall()
    nt=len(T)
    final=T[-1][1]*p['o']/1e6
    # write turn: the turn with largest arg_chars call
    wt=max(C,key=lambda c:c[5])[0]
    writeout=T[wt][1]*p['o']/1e6
    explore_out=sum(t[1] for t in T[:-1] if t[0]!=wt)*p['o']/1e6
    # prefix: first turn cw+cr+input
    pre_tok=T[0][2]+T[0][3]+T[0][4]
    prefix=pre_tok*(p['w'] if T[0][2]>1000 else p['r'])/1e6 + pre_tok*p['r']*(nt-1)/1e6
    # results cost
    res=0
    for (t,cat,tool,cmd,ch,ac) in C:
        if t+1<nt:
            tok=ch/2.4; res+=tok*(p['w']+p['r']*max(nt-t-2,0))/1e6
    # post-write results (verification)
    print(f"{id:4d} {model:6s} {arm:9s} {st:8s} ${cost:.4f} prefix_tok {pre_tok} final_out ${final:.4f} ({final/cost*100:.0f}%) write_out ${writeout:.4f} ({writeout/cost*100:.0f}%) explore_out ${explore_out:.4f} ({explore_out/cost*100:.0f}%) results ${res:.4f} ({res/cost*100:.0f}%) other ${cost-final-writeout-explore_out-res:.4f}")
