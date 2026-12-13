# Items 1, 2, 9: cost split, results share (measured chars/token), tool-free final turn, turns & marginal turn value.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
import statistics as st
def ols(X,y):
    n=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)]; b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(A[r][i])); A[i],A[p]=A[p],A[i]; b[i],b[p]=b[p],b[i]
        for j in range(n):
            if j==i: continue
            f=A[j][i]/A[i][i]
            for k in range(i,n): A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    return [b[i]/A[i][i] for i in range(n)]
def load(c,rid):
    T=c.execute("select idx,output,cache_read,cache_write,input,cost,c_output,c_read,c_write,n_calls,thinking_chars,text_chars,call_chars from turns where run=? order by idx",(rid,)).fetchall()
    C=c.execute("select turn,result_chars,arg_chars from calls where run=?",(rid,)).fetchall()
    rc=collections.Counter(); nc=collections.Counter()
    for t,r,a in C: rc[t]+=r; nc[t]+=1
    return T,rc,nc
out=[]
for w in ('cf','ho'):
    c=db(w)
    for arm in (('candidate','default','codemode') if w=='ho' else ('candidate','default','codemode')):
      for m,s in CELLS:
        rs=[r for r in cand_runs(c,w,arm) if r[1]==m and r[2]==s]
        if not rs: continue
        p=PR[m]
        data={r[0]:load(c,r[0]) for r in rs}
        # fit write_{t+1} = a*out_t + b*resch_t + d*ncalls_t + e (skip pairs where next turn misses cache)
        X=[];Y=[]
        for rid,(T,rc,nc) in data.items():
            for a,b in zip(T,T[1:]):
                if b[2] < a[2]: continue   # miss
                X.append([a[1],rc[a[0]],nc[a[0]],1]); Y.append(b[3])
        try: co=ols(X,Y)
        except ZeroDivisionError: co=[1,0.42,100,0]
        cpt=1/co[1]
        C=sum(r[4] for r in rs); n=len(rs)
        S=collections.Counter()
        for rid,(T,rc,nc) in data.items():
            N=len(T)
            for t in T:
                S['out']+=t[6]; S['w']+=t[8]; S['r']+=t[7]; S['in']+=t[5]-t[6]-t[7]-t[8]
            for t in T:
                tok=rc[t[0]]/cpt; i=t[0]
                if i+1<=N-1:
                    S['res_w']+=tok*p['w']; S['res_r']+=tok*p['r']*max(N-1-(i+1),0)
            F=T[-1]
            S['fin']+=F[5]; S['fin_out']+=F[6]; S['fin_w']+=F[8]; S['fin_r']+=F[7]
            S['fin_nocall']+= (F[9]==0); S['fin_share_mean']+=F[5]/sum(t[5] for t in T)/len(rs); S['fin_out_mean']+=F[6]/sum(t[5] for t in T)/len(rs)
            # marginal turn: cache read of non-first turns
            for t in T[1:]: S['rd_tok']+=t[2]; S['nt']+=1
        turns=st.mean(r[6] for r in rs); solved=sum(r[5]=='solved' for r in rs)
        rem = (S['rd_tok']/S['nt'])*p['r'] + (co[2]+co[3])*p['w'] + 110*p['o']   # read ctx + fixed write + ~110 tok fixed frame (confirm fit)
        if arm=='candidate':
            print(f"{w} {m:6} {s:11} n={n} $/run={C/n:.4f} solved={solved} turns={turns:.1f} | out {100*S['out']/C:.1f}% write {100*S['w']/C:.1f}% read {100*S['r']/C:.1f}% uncached-in {100*S['in']/C:.2f}% | cpt={cpt:.2f} (fit write={co[0]:.2f}*out+{co[1]:.3f}*rch+{co[2]:.0f}*nc+{co[3]:.0f}) results {100*(S['res_w']+S['res_r'])/C:.1f}% (write {100*S['res_w']/C:.1f} reads {100*S['res_r']/C:.1f})")
            print(f"     final turn {100*S['fin']/C:.1f}% (out {100*S['fin_out']/C:.1f} write {100*S['fin_w']/C:.1f} read {100*S['fin_r']/C:.1f}; non-output {100*(S['fin']-S['fin_out'])/C:.1f}%) tool-free last turns {S['fin_nocall']}/{n}; per-run-mean share {100*S['fin_share_mean']:.1f}% (out {100*S['fin_out_mean']:.1f}); removed-turn value ${rem:.4f} ({100*rem/(C/n):.1f}% of run)")
        else:
            print(f"{w} {m:6} {s:11} {arm:9} n={n} $/run={C/n:.4f} solved={solved} turns={turns:.1f} final {100*S['fin']/C:.1f}% (non-out {100*(S['fin']-S['fin_out'])/C:.1f}) removed-turn ${rem:.4f}")
