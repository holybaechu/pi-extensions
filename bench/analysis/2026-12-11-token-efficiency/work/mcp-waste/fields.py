# Per-field cost in Shellmode read results (compact tables and key: value lines) and whether the field's values are referenced later
import sys,csv,io; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
BS=chr(92)
R=runs(c,"source='automationbench' and arm='candidate'")
def split_row(s):
    try: return next(csv.reader(io.StringIO(s),skipinitialspace=False))
    except Exception: return s.split(',')
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model)
    cost=collections.Counter(); usedv=collections.Counter(); nv=collections.Counter()
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        txt=[(t['idx'],(t['thinking'] or '')+' '+(t['text'] or '')) for t in T]
        for x in C:
            if label(x) not in ('read','help+read','read+write','guess-loop','local') or not x['result_chars']: continue
            unit=x['rcost']/x['result_chars']
            lt=(' '.join(s for i,s in txt if i>=x['turn'])+' '+' '.join((y['cmd'] or '') for y in C if y['turn']>x['turn'])).lower()
            cols=None; ind=None
            for l in x['result'].split('\n'):
                m=re.match(r'^(\s*)(?:- )?[\w"|.]+\[\d+\]\{([^}]*)\}',l)
                if m: cols=m.group(2).split(','); ind=len(m.group(1)); continue
                if cols and l.startswith(' '*(ind+2)) and not re.match(r'^\s*[\w"|.]+(\[\d+\])?:',l):
                    vals=split_row(l.strip())
                    if len(vals)==len(cols):
                        for k,v in zip(cols,vals):
                            k=k.split('.')[-1]; cost[k]+=(len(v)+1)*unit; nv[k]+=1
                            vv=v.strip('"').lower()
                            if len(vv)>=4 and vv[:40] in lt: usedv[k]+=1
                    continue
                cols=None
                m=re.match(r'^\s*(?:- )?([\w"]+):\s+(.+)$',l)
                if m:
                    k=m.group(1).strip('"'); v=m.group(2); cost[k]+=(len(l)+1)*unit; nv[k]+=1
                    vv=v.strip('"').lower()
                    if len(vv)>=4 and vv[:40] in lt: usedv[k]+=1
    print('==',model,'sum of field cost %.1f%%'%(100*sum(cost.values())/tot))
    never=sum(v for k,v in cost.items() if usedv[k]==0)
    print('   fields never referenced later: %.1f%% of cost'%(100*never/tot))
    for k,v in cost.most_common(25): print('   %-22s %.2f%%  values %4d  referenced %4d'%(k,100*v/tot,nv[k],usedv[k]))
