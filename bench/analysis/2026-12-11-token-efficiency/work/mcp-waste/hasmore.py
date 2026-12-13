import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c)
for model in ['opus','sonnet']:
  for arm in ['candidate','default','codemode','direct']:
    rs=[r for r in R if r['model']==model and r['arm']==arm]
    n_hm=0; n_runs=set(); refetch=0; unsolved_hm=0; tot=0
    for r in rs:
        C=calls(c,r['id']); got=False
        for i,x in enumerate(C):
            res=x['result'] or ''
            k=len(re.findall(r'has_more(?:\?"?)\s*:\s*true',res))
            if k:
                n_hm+=k; n_runs.add(r['id']); got=True
        if got and r['status']!='solved': unsolved_hm+=1
    print(model,arm,'runs',len(rs),'has_more:true results',n_hm,'in runs',len(n_runs),'unsolved among them',unsolved_hm)
