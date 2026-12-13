import sys;sys.path.insert(0,'.')
from callcost import *
def replay(rid,remove):
    """remove turn indices (positions) entirely; returns new cost (excluding warm). Turn i's segment tokens W_i = cw(i+1).
    Remaining turn j: output same, its write = cw(j) minus removed segment if j-1 removed... approximate:
    write of turn j covers segment j-1; if j-1 removed then the write for j covers the last kept segment (already written)?"""
    ts=T[rid]; p=P[runs[rid]['model']]; n=len(ts)
    W=[ts[i+1]['cw'] if i+1<n else ts[i]['out'] for i in range(n)]
    cost=0.0; removed_tok=0
    for j in range(n):
        if j in remove:
            removed_tok+=W[j]; continue
        t=ts[j]
        cost+=t['co']+t['inp']*p['i']/1e6
        # write: segment j-1 content; if j-1 removed, the write in turn j would carry segment(prev kept)?? prev kept seg was written already only if its next turn kept.
        # build: write of turn j = W[j-1] if j-1 kept; plus any kept segments whose following turn was removed (they are written now)
        wtok=0
        k=j-1
        while k>=0:
            if k in remove: k-=1; continue
            wtok+=W[k] if k==j-1 or all((q in remove) for q in range(k+1,j)) else 0
            break
        if j==0: wtok=t['cw']
        cost+=wtok*p['w']/1e6
        rtok=t['cr']-sum(W[k] for k in remove if k<j-1)
        # if j-1 removed but the write accounted earlier seg, those tokens now not read but written: subtract
        if j>0 and (j-1) in remove:
            k=j-1
            while k>=0 and k in remove: k-=1
            if k>=0: rtok-=W[k]
        cost+=max(0,rtok)*p['r']/1e6
    return cost
if __name__=='__main__':
    # sanity: no removal reproduces cost
    import statistics as st
    d=[replay(r,set())/(runs[r]['cost']-(runs[r]['warm'] or 0)) for r in runs]
    print('sanity',min(d),max(d),st.mean(d))
