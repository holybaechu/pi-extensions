# Solve-risk check for write-echo cuts: values that appear only in a write result (not in the call's args or earlier context) and are used later
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from write_echo import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    uses=collections.Counter(); ex=[]
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        txt={t['idx']:(t['thinking'] or '')+' '+(t['text'] or '') for t in T}
        for i,x in enumerate(C):
            if label(x) not in('write','read+write'): continue
            before=' '.join((y['cmd'] or '')+' '+(y['result'] or '') for y in C if y['turn']<x['turn'])+' '.join(v for k,v in txt.items() if k<=x['turn'])+(x['cmd'] or '')
            after=' '.join((y['cmd'] or '') for y in C if y['turn']>x['turn'])+' '.join(v for k,v in txt.items() if k>x['turn'])
            cn=norm(x['cmd'])
            for l in (x['result'] or '').split('\n'):
                m=re.match(r'^\s*(?:-\s*)?"?([\w.|]+)"?:\s*(.+)$',l)
                if not m: continue
                v=m.group(2).strip().strip('"')
                if len(v)<6 or v in before: continue
                if v in after:
                    t=tag(l,x['cmd'],cn); uses[(t or 'other',m.group(1))]+=1
                    if len(ex)<12: ex.append((r['id'],x['turn'],m.group(1),v[:40]))
    print(model,dict(uses),ex)
