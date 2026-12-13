import sys;sys.path.insert(0,'.')
from p1_tests import *
def plan2(r):
    src='swe-rebench'; kinds=[tk(k) for k in turn_kinds(r)]
    e=[i for i,k in enumerate(kinds) if k=='edit_src' and not all(vcat(c,src)=='changelog' for c in C.get((r,T[r][i]['idx']),[]))]
    if not e: return set()
    l=e[-1]; rem=set()
    post=[i for i in range(l+1,len(kinds)) if kinds[i]!='final']
    cats={i:[vcat(c,src) for c in C.get((r,T[r][i]['idx']),[])] for i in post}
    for i in post:
        if all(x in('diff_status','changelog','lint_build') for x in cats[i]): rem.add(i)
    tr=[i for i in post if 'test_run' in cats[i] and i not in rem]
    rem|=set(tr[1:])
    return rem
for m in ['opus','sonnet']:
  for arm in ['candidate','default']:
    base=0; a=0; b=0; ab=0
    for r in runs:
        if runs[r]['source']!='swe-rebench' or runs[r]['model']!=m or runs[r]['arm']!=arm: continue
        x=replay(r,set()); base+=x
        p1=plan(r,1); p2=plan2(r)
        a+=x-replay(r,p1); b+=x-replay(r,p2); ab+=x-replay(r,p1|p2)
    print(m,arm,'P1v1 %.1f%% P2 alone %.1f%% P1v1+P2 %.1f%% -> P2 incremental %.1f%%'%(100*a/base,100*b/base,100*ab/base,100*(ab-a)/base))
