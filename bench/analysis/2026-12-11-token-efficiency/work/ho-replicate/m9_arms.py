# Item 9b: candidate minus other arm, per cell, cost components and turns; per-task slope of cost on turns
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
for w in ('cf','ho'):
    c=db(w)
    for m,s in CELLS:
        A={}
        for arm in ('candidate','default','codemode'):
            rs=c.execute("select task,cost,turns,c_output,c_write,c_read,thinking_chars,result_chars,n_calls,c_warm from runs where arm=? and model=? and source=?"+(" and exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')" if w=='cf' else ''),(arm,m,s)).fetchall()
            A[arm]=rs
        def mean(arm,i): return st.mean(r[i] for r in A[arm])
        line=f"{w} {m:6} {s:11} turns c/d/cm {mean('candidate',2):.1f}/{mean('default',2):.1f}/{mean('codemode',2):.1f}"
        for b in ('default','codemode'):
            dT=mean('candidate',2)-mean(b,2); dC=mean('candidate',1)-mean(b,1)
            line+=f" | vs {b}: dturns {dT:+.1f} dcost {dC:+.4f} (out {mean('candidate',3)-mean(b,3):+.4f} write {mean('candidate',4)-mean(b,4):+.4f} read {mean('candidate',5)-mean(b,5):+.4f}; warm {mean('candidate',9)-mean(b,9):+.4f}) $/turn-diff {dC/dT if abs(dT)>0.3 else float('nan'):.4f}"
        print(line)
        # within-arm candidate: slope of run cost on turns, task fixed effects (demeaned)
        by=collections.defaultdict(list)
        for r in A['candidate']: by[r[0]].append((r[2],r[1]))
        num=den=0
        for t,v in by.items():
            mt=st.mean(x[0] for x in v); mc=st.mean(x[1] for x in v)
            for x in v: num+=(x[0]-mt)*(x[1]-mc); den+=(x[0]-mt)**2
        print(f"     within-task slope of candidate run cost on turns: ${num/den:.4f}/turn (includes the content of the extra turns)")
