# Upper-bound solve risk: if the model chained `&& shellmode done` onto every call that edits+tests (or tests) before the real end,
# which runs would have ended early? Two gates: plain exit code (as recorded) and pipefail (exit 0 AND no failure text).
import sqlite3, sys, collections
sys.path.insert(0,'.')
from base import classify, DB
from risk import FAILC
c=sqlite3.connect(DB,uri=True)
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    R=collections.Counter(); lst=[]
    for rid,st in c.execute("select id,status from runs where arm='candidate' and exp not like '%direct' and source=? and model=?",(src,model)).fetchall():
        calls=c.execute("select turn,cmd,result,is_error from calls where run=? order by turn,idx",(rid,)).fetchall()
        last=max(x[0] for x in calls)
        R['runs']+=1; R['solved']+=st=='solved'
        for pat in ('wt','t'):
          for gate in ('exit','pipefail'):
            hit=None
            for (t,cmd,res,err) in calls:
                if t>=last: break
                L=classify(cmd)
                if pat=='wt' and not ('write' in L and 'test' in L): continue
                if pat=='t' and 'test' not in L: continue
                if err: continue
                if gate=='pipefail' and FAILC.search(res or ''): continue
                # would end here; was there later write (real work after)?
                if any('write' in classify(x[1]) for x in calls if x[0]>t): hit=t; break
            if hit is not None:
                R[f'{pat}-{gate}']+=1; R[f'{pat}-{gate}-solved']+= st=='solved'
                if pat=='wt' and gate=='pipefail': lst.append((rid,st,hit,last))
    print(model,src,dict(R)); print('   wt-pipefail runs:',lst)
