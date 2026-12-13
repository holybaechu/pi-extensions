import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model)
    agg=collections.defaultdict(lambda:[0,0.0,0])
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        for x in C:
            if plabel(x,'candidate') not in('read','help+read','read+write','local'): continue
            inv=invocations(x['cmd']); ts=[t for t,_ in inv] or [m for m in re.findall(r'shellmode\s+(?:--json\s+)?zapier\s+(?:--json\s+)?([a-z_]+)',x['cmd'] or '')] or ['(local)']
            for t in set(ts):
                a=agg[t]; a[0]+=1; a[1]+=x['rcost']/len(set(ts)); a[2]+=x['result_chars']/len(set(ts))
    print('==',model)
    for k,a in sorted(agg.items(),key=lambda kv:-kv[1][1])[:14]: print('  %-40s calls %3d  res$ %.3f = %4.1f%%  chars/call %5.0f'%(k,a[0],a[1],100*a[1]/tot,a[2]/a[0]))
