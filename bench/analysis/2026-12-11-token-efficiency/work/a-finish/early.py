# Early-stop exposure: tool turns before the last one that ran tests/builds, exited 0, showed no failure text,
# and were followed by later writes. Upper bound if done were chained onto every such call.
import sqlite3, re, json, sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-finish')
from last import classify, strip_heredoc
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
FAIL=re.compile(r"(FAILED|FAILURE|\bfailed\b|panicked|BUILD FAILURE|\bERROR\b|Traceback|error\[|error:|\d+ errors?\b|Failures: [1-9]|Errors: [1-9])")
res={}
for m in ['opus','sonnet']:
  for src in ['swe-rebench','shellbench']:
    hits=[]
    for rid,status in db.execute("select id,status from runs where arm='candidate' and model=? and source=? and exp not like '%direct'",(m,src)):
        turns=[t for (t,) in db.execute("select distinct turn from calls where run=? order by turn",(rid,))]
        cl={}
        for t in turns:
            cs=db.execute("select cmd,result,is_error from calls where run=? and turn=?",(rid,t)).fetchall()
            cl[t]=(classify([c[0] or '' for c in cs]), any(c[2] for c in cs), any(FAIL.search(c[1] or '') for c in cs))
        last=turns[-1]
        if src=='swe-rebench':
            cand=[t for t in turns[:-1] if cl[t][0] in('test','write+test') and not cl[t][1] and not cl[t][2]]
        else:  # SB: a deliverable write that exits 0, before the last
            cand=[t for t in turns[:-1] if cl[t][0]=='write' and not cl[t][1]]
        # later writes after first candidate
        if cand:
            t0=cand[0]
            later=[t for t in turns if t>t0 and 'write' in cl[t][0]]
            if later: hits.append((rid,status,t0,last,len(later)))
    print(m,src,'runs with a clean test/write before last turn followed by later writes:',len(hits),hits)
