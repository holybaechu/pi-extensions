"""Series-collapse exposure: names the run later typed (commands, final text) that, under the digest, would have been shown
only inside a collapsed series (never verbatim in any other output before use)."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
runs=c.execute("select id,model,arm,task,status from runs where exp not like '%direct' and source='shellbench' and arm='candidate'").fetchall()
tot=collections.Counter(); ex=[]
for rid,model,arm,task,st in runs:
    cl=c.execute("select turn,cmd,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    text_final=' '.join(x[0] or '' for x in c.execute("select text from turns where run=?",(rid,)))
    verb=set(); coll=set(); used=[]
    for t,cmd,res in cl:
        res=res or ''
        # names used in this cmd
        for n in coll-verb:
            if n in (cmd or ''): used.append((t,n))
        L,bl=blocks(res); inblk=set()
        for i,j,k in bl:
            seg=L[i:j]
            names=[l.rstrip().rpartition('/')[2] for l in seg]
            out=collapse(names)
            shown={x for x in out}
            for nm in names:
                if nm not in shown: coll.add(nm)
                inblk.add(nm)
        # verbatim elsewhere in output (outside listing blocks)
        rest='\n'.join(l for idx_,l in enumerate(L) if not any(i<=idx_<j for i,j,k in bl))
        for n in list(coll):
            if n in rest: verb.add(n)
    final_used=[n for n in coll-verb if n in text_final]
    tot[model,'runs']+=1; tot[model,'collapsed_names']+=len(coll); tot[model,'typed_before_verbatim']+=len(set(n for t,n in used)); tot[model,'final_text_only_collapsed']+=len(final_used)
    if used or final_used: ex.append((model,rid,task[:20],st,sorted(set(n for t,n in used))[:3],final_used[:3]))
print(dict(tot))
for e in ex: print(e)
