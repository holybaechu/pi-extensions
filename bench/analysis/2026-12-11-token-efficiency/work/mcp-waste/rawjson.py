# Raw JSON printed in Shellmode results (via --json, cat of saved file, python json.dumps): cost and saving if shown as the compact view
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
from view import render
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model)
    raw=0; rawcost=0; save=0; n=0; how=collections.Counter(); pretty=0
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r)
        for x in C:
            if not x['result_chars']: continue
            unit=x['rcost']/x['result_chars']
            res=x['result']
            for l in res.split('\n'):
                s=l.strip()
                if len(s)>=200 and s[0] in '{[':
                    v=render(s+'\n')
                    vl=len(v) if v is not None else 0.742*len(s)
                    n+=1; raw+=len(s); rawcost+=len(s)*unit
                    # token-aware: json 2.15 c/t vs view 1.98 c/t
                    save+=max(0,len(s)-vl*2.15/1.98)*unit
                    cmd=x['cmd'] or ''
                    how['--json' if '--json' in cmd else ('cat' if re.search(r'\bcat\b',cmd) else ('python' if 'python' in cmd else 'other'))]+=len(s)*unit
            if re.search(r'json\.dumps\([^)]*indent',x['cmd'] or ''): pretty+=x['rcost']
    print(model,'raw JSON lines',n,'cost $%.3f = %.1f%%'%(rawcost,100*rawcost/tot),'view would save $%.3f = %.1f%%'%(save,100*save/tot),{k:'%.1f%%'%(100*v/tot) for k,v in how.items()},'pretty-printed json via python $%.3f=%.1f%%'%(pretty,100*pretty/tot))
