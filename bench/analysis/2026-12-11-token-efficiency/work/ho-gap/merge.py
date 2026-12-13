# Upper bound for batching: turns whose every call returned a short non-error result (<300 chars) and that are followed by another tool turn.
# Merging such a turn into the next saves one request: the next request's cache read of the context + ~65 frame tokens + the turn's thinking/text (inferred: thinking may move, not vanish).
import sqlite3, statistics as st
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for name,db,ho in [('ho','D:/Projects/epsilon/.audit/edge3/heldout.db',1),('cf','D:/Projects/epsilon/.audit/edge3/edge3.db',0)]:
    c=sqlite3.connect('file:'+db+'?mode=ro',uri=True)
    runs={r[0]:r[1:] for r in c.execute("select id,model,arm,task,cost+(case when ? then c_warm else 0 end) from runs where source='swe-rebench'",(ho,))}
    turns={}
    for r in c.execute("select run,idx,cache_read,n_calls,c_output,output from turns order by run,idx"):
        if r[0] in runs: turns.setdefault(r[0],[]).append(r)
    calls={}
    for r in c.execute("select run,turn,result_chars,is_error,cmd from calls"):
        if r[0] in runs: calls.setdefault((r[0],r[1]),[]).append(r)
    agg={}
    for rid,(model,arm,task,cost) in runs.items():
        ts=turns.get(rid,[]); po,pw,pr=P[model]; n=0; usd=0
        for i,t in enumerate(ts[:-2]):
            cl=calls.get((rid,i),[])
            if cl and all((x[2] or 0)<300 and not x[3] for x in cl) and calls.get((rid,i+1)):
                n+=1; usd+=ts[i+1][2]*pr/1e6+65*po/1e6
        a=agg.setdefault((model,arm),{}).setdefault(task,[]); a.append((n,usd,cost))
    for (model,arm),d in sorted(agg.items()):
        N=st.mean(st.mean(x[0] for x in v) for v in d.values()); U=st.mean(st.mean(x[1] for x in v) for v in d.values()); C=st.mean(st.mean(x[2] for x in v) for v in d.values())
        print(f"{name} {model:6} {arm:9} short-result turns/run {N:.2f}  merge saving ${U:.4f}/run = {100*U/C:.1f}% of arm cost")
