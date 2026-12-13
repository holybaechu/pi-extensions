# Proxy for "model intended this call as its last": turn text/thinking says final/confirm/wrap up/one last/double-check.
import sqlite3, re, sys, collections
sys.path.insert(0,'.')
from base import classify, DB
c=sqlite3.connect(DB,uri=True)
INT=re.compile(r"\b(final(ly)?|one last|last check|wrap(ping)? up|sanity check|double[- ]check|confirm|verify (everything|the (full|whole))|full (test )?suite|everything (passes|works)|all good|done\b|finish(ed)?)",re.I)
res=collections.defaultdict(collections.Counter); ex=collections.defaultdict(list)
for rid,model,source in c.execute("select id,model,source from runs where arm='candidate' and exp not like '%direct'").fetchall():
    ts=c.execute("select idx,n_calls,coalesce(text,'')||' '||coalesce(thinking,'') from turns where run=? order by idx",(rid,)).fetchall()
    tool=[t for t in ts if t[1]>0]
    k=(model,source[:3])
    for j,t in enumerate(tool):
        if not INT.search(t[2]): continue
        last = (j==len(tool)-1)
        res[k]['intent_turns']+=1
        if last: res[k]['intent_last']+=1; continue
        # what happened after: more writes?
        calls=c.execute("select cmd,is_error,result from calls where run=? and turn=?",(rid,t[0])).fetchall()
        laterw=c.execute("select cmd from calls where run=? and turn>?",(rid,t[0])).fetchall()
        anyw=any('write' in classify(x[0]) for x in laterw)
        err=any(x[1] for x in calls)
        res[k]['intent_notlast']+=1
        if err: res[k]['intent_notlast_err']+=1
        if anyw: res[k]['intent_notlast_then_write']+=1; ex[k].append((rid,t[0],INT.search(t[2]).group(0),t[2][:150].replace('\n',' '),err))
for k in sorted(res): print(k,dict(res[k]))
for k in sorted(ex):
    print(k)
    for e in ex[k][:8]: print('  ',e)
