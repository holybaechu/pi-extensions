import sqlite3,re,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
def cls(cmd,tool,arg):
    c=cmd or ''
    if tool=='write' or 'cat >' in c or 'tools.write' in c or 'const note' in c: return 'write_note'
    if tool=='edit' or 'tools.edit' in c or 'python3 - <<' in c: return 'fix_note'
    if re.search(r'find \. ',c) and ('head -100' in c or 'tail -n +101' in c or 'head -200' in c) : return 'listing+'
    if 'rg -il' in c: return 'listing+'
    return 'read'
rows=[]
for r,model,arm,cost,nt in db.execute("select id,model,arm,cost,turns from runs where task like '507c59%' and exp not like '%direct' order by model,arm,id"):
    pr=P[model]
    turns=db.execute("select idx,output,cache_write,cache_read,input,cost,thinking_chars,text_chars from turns where run=? order by idx",(r,)).fetchall()
    n=len(turns)
    agg={}
    def add(k,v): agg[k]=agg.get(k,0)+v
    # prefix: first turn cw+cr+input
    t0=turns[0]
    add('prefix',(t0[2]*pr[1]+t0[3]*pr[2]+t0[4]*pr[3])/1e6)
    for i,t in enumerate(turns):
        calls=db.execute("select tool,cmd,arg_chars,result_chars from calls where run=? and turn=?",(r,t[0])).fetchall()
        later=n-1-i  # turns after this one
        # output split: final text vs calls
        outc=t[1]*pr[0]/1e6
        if not calls: add('final_text',outc)
        else:
            tot=sum(c[2] for c in calls) or 1
            for c in calls:
                add('out:'+cls(c[1],c[0],c[2]),outc*c[2]/tot)
        if i+1<n:
            nxt=turns[i+1]
            rtok=max(nxt[2]-t[1],0)  # result tokens approx
            rch=sum(c[3] for c in calls) or 1
            # output tokens of this turn also get cache-written next turn -> attribute to same class
            for c in calls:
                k=cls(c[1],c[0],c[2])
                tok=rtok*c[3]/rch
                add('res:'+k,(tok*pr[1]+tok*pr[2]*(later-1))/1e6)
            # this turn's output tokens written+re-read
            tot=sum(c[2] for c in calls) or 1
            for c in calls:
                k=cls(c[1],c[0],c[2]); tok=t[1]*c[2]/tot
                add('owr:'+k,(tok*pr[1]+tok*pr[2]*(later-1))/1e6)
        # cache read of prefix per turn after first
        if i>0: add('prefix_reread',turns[0][2]*0+ (t0[2]+t0[3]+t0[4])*pr[2]/1e6)
    s=sum(agg.values())
    rows.append((model,arm,r,cost,s,agg))
    print(model,arm,r,f"cost {cost:.4f} attributed {s:.4f}",' '.join(f"{k}={v:.4f}" for k,v in sorted(agg.items(),key=lambda x:-x[1])))
