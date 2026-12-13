import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from writes import *
ENV=re.compile(r'^(success: true|invocation_id: \S+|response_uuid: \S+|status: success|has_more: false|(result_count|total_rows|count|total): "?\d+"?)$')
SH=re.compile(r'\(every row also has (.*)\):$')
for m in ['opus','sonnet']:
    b,_,_=tpc(m); R=runs(m); tot=sum(r['cost'] for r in R); e=0; d=0; ej=0
    for r in R:
        T=turns(r['id']); n=len(T); seen=set()
        for c in calls(r['id']):
            u=unit(m,n,c['turn'])*b
            for s in segs(c['result']):
                k=s.strip()
                if kind(s) or (len(k)>80 and k in seen): seen.add(k); continue
                seen.add(k)
                if s.startswith('{'):
                    ej+=sum(len(x) for x in re.findall(r'"(?:invocation_id|response_uuid)": "[^"]+", |"status": "success", ',s))*u; continue
                for l in s.split('\n'):
                    if ENV.match(l): e+=(len(l)+1)*u
                    mm=SH.search(l)
                    if mm: d+=sum(len(x)+2 for x in re.findall(r'\w[\w.]*=(?:false|null|""|\[\]|\{\})(?=,|$)',mm.group(1)))*u
    print(m,'envelope view %.2f%% raw-json %.2f%% dead-shared %.2f%%'%(100*e/tot,100*ej/tot,100*d/tot))
