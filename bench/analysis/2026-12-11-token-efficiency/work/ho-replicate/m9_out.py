# Item 9c: output tokens per run split by thinking/text/call chars and calls, candidate vs codemode/default
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
for w in ('cf','ho'):
    c=db(w)
    for m,s in CELLS:
        out=[]
        for arm in ('candidate','default','codemode'):
            q="select r.id from runs r where arm=? and model=? and source=?"+(" and exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')" if w=='cf' else '')
            ids=[x[0] for x in c.execute(q,(arm,m,s))]
            r=c.execute("select sum(output),sum(thinking_chars),sum(text_chars),sum(call_chars),sum(n_calls),count(*) from turns where run in (%s)"%','.join(map(str,ids))).fetchone()
            n=len(ids)
            out.append(f"{arm}: out {r[0]/n:.0f} tok, think {r[1]/n:.0f} ch, text {r[2]/n:.0f} ch, call args {r[3]/n:.0f} ch, calls {r[4]/n:.1f}, turns {r[5]/n:.1f}")
        print(w,m,s,' | '.join(out))
