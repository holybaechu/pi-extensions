import sys;sys.path.insert(0,'.')
from replay import *
TESTPATH=re.compile(r"(/tests?/|__tests__|_test\.|test_\w+\.py|Test\w*\.java|\.spec\.|\.test\.|src/test|testing\w*/|surefire-reports)")
def plan(rid,variant):
    src=runs[rid]['source']
    ks=turn_kinds(rid); kinds=[tk(k) for k in ks]
    e=[i for i,k in enumerate(kinds) if k=='edit_src']
    if not e: return set()
    f=e[0]; rem=set()
    tw=[i for i in range(len(kinds)) if i>f and any(vcat(c,src)=='test_write' for c in C.get((rid,T[rid][i]['idx']),[]))]
    if not tw: return set()
    for i in range(f+1,len(kinds)):
        cl=C.get((rid,T[rid][i]['idx']),[])
        if not cl: continue
        cats=[vcat(c,src) for c in cl]
        if all(x in('test_write','stash_verify') for x in cats): rem.add(i); continue
        if variant>=2:
            if all(x=='look' for x in cats) and all(TESTPATH.search(c['cmd'] or '') for c in cl): rem.add(i); continue
    if variant>=2:
        # test runs: keep only the last test_run turn after first fix
        tr=[i for i in range(f+1,len(kinds)) if i not in rem and kinds[i]=='test']
        for i in tr[:-1]:
            if i>min(tw): rem.add(i)
    return rem
for src in ['swe-rebench']:
  for m in ['opus','sonnet']:
    for arm in ['candidate','default']:
      for v in [1,2]:
        base=0; new=0; nrem=0; per=[]
        for r in runs:
            if runs[r]['source']!=src or runs[r]['model']!=m or runs[r]['arm']!=arm: continue
            b=replay(r,set()); rem=plan(r,v); x=replay(r,rem)
            base+=b; new+=x; nrem+=len(rem)
            if rem: per.append((r,runs[r]['task'][:10],runs[r]['status'][:3],len(rem),round(100*(b-x)/b)))
        print(m,arm,'variant',v,'saving %.1f%% removed turns %d'%(100*(base-new)/base,nrem))
        if v==2 and arm=='candidate': print('   ',per)
