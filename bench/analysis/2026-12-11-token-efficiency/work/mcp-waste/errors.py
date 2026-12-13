import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model)
    cause=collections.Counter(); causecost=collections.Counter(); bytask=collections.Counter(); ex={}
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        for x in C:
            el=err_lines(x['result'])
            if not el: continue
            cs=[err_cause(l) for l in el if not l.strip().startswith('Usage:')]
            if not cs: continue
            ninv=max(1,len(re.findall(r'shellmode\s',x['cmd'] or '')))
            frac=min(1,len(cs)/ninv)
            for k in cs:
                kk=k if not k.startswith('other') else 'other'
                cause[kk]+=1; causecost[kk]+=(x['ocost']+x['rcost'])*frac/len(cs)
                ex.setdefault(kk,[]).append(k[:90])
                bytask[r['task']]+=1
    print('==',model,'tot $%.3f'%tot)
    for k,v in cause.most_common(): print('   %-26s n %3d  cost-share $%.3f = %.1f%%'%(k,v,causecost[k],100*causecost[k]/tot))
    print('  ',bytask.most_common())
    print('  other examples:',collections.Counter(ex.get('other',[])).most_common(12))
