# Own replay: final-turn pools per cell, from scratch.
import sqlite3, statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':dict(o=20,w=5,r=.2,i=4),'sonnet':dict(o=10,w=2.5,r=.1,i=2)}
# chars/token of final text: turns with no thinking, no calls
for m in PR:
    rows=db.execute("select t.output,t.text_chars from turns t join runs r on r.id=t.run where r.model=? and t.n_calls=0 and t.thinking_chars=0 and t.text_chars>200",(m,)).fetchall()
    print(m,'text-only turns',len(rows),'chars/tok median',round(st.median(c/o for o,c in rows),2))
cells={}
q="""select r.id,r.model,r.source,r.exp,r.cost from runs r where r.arm='candidate'"""
out=[]
for rid,m,src,exp,cost in db.execute(q).fetchall():
    ts=db.execute("select idx,input,output,cache_read,cache_write,cost,c_output,c_read,c_write,n_calls,stop,thinking_chars,text_chars from turns where run=? order by idx",(rid,)).fetchall()
    last=ts[-1]
    if last[9]!=0 or last[10]!='stop':
        out.append((rid,m,src,exp,cost,None)); continue
    p=PR[m]
    cin=last[1]*p['i']/1e6
    text_tok=min(last[2], last[12]/3.0)  # placeholder ratio; refined below
    out.append((rid,m,src,exp,cost,dict(F=last[5],out=last[6],rd=last[7],wr=last[8],cin=cin,outtok=last[2],tc=last[12],th=last[11])))
import json
json.dump(out,open('D:/Projects/epsilon/.audit/edge3/work/a-finish/pool.json','w'))
