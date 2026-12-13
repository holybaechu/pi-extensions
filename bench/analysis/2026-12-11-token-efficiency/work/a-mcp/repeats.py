import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from writes import *
def tool_of(s):
    k=sig(s); return k[0] if k else '?'
for m in ['opus','sonnet']:
    b,_,_=tpc(m); R=runs(m); tot=sum(r['cost'] for r in R)
    sv=collections.Counter(); samecmd=collections.Counter(); bytask=collections.Counter(); solved_hit=collections.Counter()
    for r in R:
        T=turns(r['id']); n=len(T); seen={}
        for c in calls(r['id']):
            u=unit(m,n,c['turn'])*b
            for s in segs(c['result']):
                if kind(s): seen.setdefault(s.strip(),c['cmd']); continue
                key=s.strip()
                if len(key)>80 and key in seen:
                    v=(len(s)+1-80)*u; sv[tool_of(s)]+=v; bytask[r['task']]+=v
                    solved_hit[r['status']]+=v
                else: seen[key]=c['cmd']
    print('==',m,'total %.2f%%'%(100*sum(sv.values())/tot))
    for k,v in sv.most_common(6): print('   %-14s %.2f%%'%(k,100*v/tot))
    for k,v in bytask.most_common(5): print('   ',k,'%.2f%%'%(100*v/tot))
    print('   by status',{k:'%.2f%%'%(100*v/tot) for k,v in solved_hit.items()})
