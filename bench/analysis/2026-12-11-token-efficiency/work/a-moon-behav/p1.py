import sys;sys.path.insert(0,'.')
from cls import *
ASK=('helidon','apache__hugegraph')
def kinds(rid): return [[ccat(c) for c in C.get((rid,t['idx']),[])] for t in T[rid]]
def plan(rid,v):
    ks=kinds(rid)
    e=[i for i,k in enumerate(ks) if 'src' in k]
    if not e: return set()
    f=e[0]; rem=set()
    tw=[i for i in range(f+1,len(ks)) if 'testw' in ks[i]]
    if not tw and v<3: return set()
    for i in range(f+1,len(ks)):
        k=ks[i]
        if not k: continue
        if all(x in('testw','stash') for x in k): rem.add(i)
        elif v>=2 and all(x in ('look','read') for x in k):
            cl=C.get((rid,T[rid][i]['idx']),[])
            if all(TESTP.search(re.sub(r"\s+","/", (c['cmd'] or c['args'] or ''))) or re.search(r"(src/test|__tests__|_test\.|Test\.java|test_\w+\.py|\.spec\.|surefire)",(c['cmd'] or c['args'] or '')) for c in cl): rem.add(i)
    return rem
if __name__=='__main__':
  for m in ['opus','sonnet']:
    for arm in ['candidate','default','codemode']:
      for v in [1,2]:
        for excl in [(),ASK,ASK+('harbor',)]:
          base=new=0; per=[]
          for r in runs:
            R=runs[r]
            if R['source']!='swe-rebench' or R['model']!=m or R['arm']!=arm: continue
            b=replay(r,set()); base+=b
            if any(R['task'].startswith(x) for x in excl): new+=b; continue
            rem=plan(r,v); x=replay(r,rem); new+=x
            if rem: per.append((r,R['task'][:8],R['status'][:1],len(rem),round(100*(b-x)/b)))
          print(m,arm,'v%d excl=%d  saving %.1f%%  nruns=%d'%(v,len(excl),100*(base-new)/base,len(per)), per if (v==1 and excl==()) else '')
