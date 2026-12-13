import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
ids=[int(x) for x in sys.argv[1:]] or [r[0] for r in db.execute("select id from runs where task like 'bb5136%' and exp not like '%direct' order by model,arm,rep")]
for r in ids:
    model,arm,cost,status=db.execute("select model,arm,cost,status from runs where id=?",(r,)).fetchone()
    po,pw,pr=P[model]
    turns=db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(r,)).fetchall()
    n=len(turns)
    first=turns[0][4]
    last=turns[-1]
    final_cost=last[1]*po/1e6
    # tool results cost
    rows=[]
    tot_res=0
    for t in turns[:-1]:
        idx=t[0]
        calls=db.execute("select idx,result_chars,cmd from calls where run=? and turn=?",(r,idx)).fetchall()
        rc=sum(c[1] for c in calls)
        nxt=turns[idx+1]
        restok=max(nxt[2]-t[1],0)  # cache write next turn minus this turn's output
        later=n-(idx+1)
        for c in calls:
            share=restok*c[1]/rc if rc else 0
            d=share*pw/1e6+share*pr/1e6*(later-1)
            rows.append((idx,c[0],c[1],round(share),round(d,4),(c[2] or '')[:70].replace('\n',' ')))
            tot_res+=d
    out=sum(t[1] for t in turns)*po/1e6
    print(f"## {r} {model} {arm} {status} ${cost:.4f} turns={n} first-turn=${first:.4f} out_all=${out:.4f} final-msg-out=${final_cost:.4f} ({100*final_cost/cost:.1f}%) results=${tot_res:.4f} ({100*tot_res/cost:.1f}%)")
    for x in rows: print("   ",x)
