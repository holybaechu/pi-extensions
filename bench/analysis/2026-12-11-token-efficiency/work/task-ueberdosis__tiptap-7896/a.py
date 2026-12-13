import sqlite3,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
runs=db.execute("select id,model,arm,cost,turns,n_calls,t_output,t_write,t_read,result_chars,thinking_chars,c_output,c_write,c_read,c_input from runs where task like 'ueberdosis__tiptap-7%' and exp not like '%direct' order by model,arm,id").fetchall()
from collections import defaultdict
g=defaultdict(list)
for r in runs:
    g[(r[1],r[2])].append(r)
    print(r)
print()
for k,v in g.items():
    print(k,'med cost',round(st.median(x[3] for x in v),4),'turns',st.median(x[4] for x in v),'out',st.median(x[6] for x in v),'write',st.median(x[7] for x in v),'read',st.median(x[8] for x in v),'c_out',round(st.median(x[11] for x in v),4),'c_write',round(st.median(x[12] for x in v),4),'c_read',round(st.median(x[13] for x in v),4))
# per call marginal cost and duplicated lines
print()
for r in runs:
    rid,model=r[0],r[1]
    po,pw,pr,_=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,cost,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(rid,)).fetchall()
    N=len(T)
    seen=set();out=[]
    for c in db.execute("select turn,idx,tool,cmd,result,result_chars,is_error,exit_code from calls where run=? order by turn,idx",(rid,)):
        lines=[l.strip() for l in (c[4] or '').split('\n') if len(l.strip())>15]
        dup=sum(len(l) for l in lines if l in seen); seen.update(lines)
        if dup>300: out.append((c[0],c[1],c[5],dup))
    # first turn prefix cost
    t0=T[0]
    pre=(t0[2]*pw+t0[3]*pr)/1e6
    # cost of read-in of 1st-turn prefix in later turns
    print(rid,model,r[2],'N',N,'prefix write $%.4f'%pre,'dup-results',out)
