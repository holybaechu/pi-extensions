import sys;sys.path.insert(0,'.')
from p1 import *
def plan2(r):
    ks=kinds(r)
    e=[i for i,k in enumerate(ks) if 'src' in k]
    if not e: return set(),{}
    l=e[-1]; rem=set(); parts=collections.Counter()
    post=[i for i in range(l+1,len(ks)) if ks[i]]
    for i in post:
        if all(x in('git','chlog','lint') for x in ks[i]): rem.add(i); parts['+'.join(sorted(set(ks[i])))]+=1
    tr=[i for i in post if 'test' in ks[i] and i not in rem]
    for i in tr[1:]: rem.add(i); parts['rerun']+=1
    return rem,parts
for m in ['opus','sonnet']:
  for arm in ['candidate','default']:
    base=a=b=ab=0; P=collections.Counter(); n=0
    for r in runs:
        R=runs[r]
        if R['source']!='swe-rebench' or R['model']!=m or R['arm']!=arm: continue
        x=replay(r,set()); base+=x
        p1=plan(r,1) if not any(R['task'].startswith(t) for t in ASK) else set()
        p2,parts=plan2(r); P.update(parts); n+=bool(p2)
        a+=x-replay(r,p1); b+=x-replay(r,p2); ab+=x-replay(r,p1|p2)
    print(m,arm,'P1v1(excl ask) %.1f%%  P2 alone %.1f%%  both %.1f%%  P2 incr %.1f%% runs_with_P2=%d'%(100*a/base,100*b/base,100*ab/base,100*(ab-a)/base,n),dict(P))
