import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for rid,model,arm in db.execute("select id,model,arm from runs where task like 'ueberdosis__tiptap-7%' and exp not like '%direct' order by model,arm,id").fetchall():
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write,cache_read,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(rid,)).fetchall()
    N=len(T)
    tot_think=sum(t[4] for t in T); tot_text=sum(t[5] for t in T); tot_call=sum(t[6] for t in T)
    rows=[]
    for c in db.execute("select turn,idx,cat,arg_chars,result_chars,tool_ms,substr(replace(cmd,char(10),' '),1,70) from calls where run=? order by turn,idx",(rid,)):
        t=c[0]
        W=(T[t+1][2] if t+1<N else 0)
        later=max(0,N-t-2)
        # result cost: approx result tokens = result_chars/2.4
        rt=c[4]/2.4
        rc=rt*pw/1e6+rt*pr*later/1e6
        rows.append((t,c[2],c[3],c[4],round(rc,4),c[5],c[6]))
    print(f"== {rid} {model} {arm} N={N} think={tot_think} text={tot_text} callargs={tot_call}")
    for r in rows: print('  ',r)
