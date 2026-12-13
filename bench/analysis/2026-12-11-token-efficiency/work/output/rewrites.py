# Whole-file rewrites: heredoc/write bodies to a path already written earlier in the run (chars beyond the first write).
import sqlite3,re,collections,json,sys
sys.path.insert(0,'.')
from args import HD, db, P
TGT=re.compile(r"(?:cat|tee)\s*(?:-a\s*)?>{1,2}?\s*(\"[^\"]+\"|'[^']+'|\S+)")
agg=collections.defaultdict(collections.Counter);costs=collections.Counter();runs=collections.Counter()
for rid,model,arm,src,cost in db.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench'"):
    k=(model,src,arm);costs[k]+=cost;runs[k]+=1
    seen={}
    for tool,aj in db.execute("select tool,args_json from calls where run=? order by turn,idx",(rid,)):
        a=json.loads(aj);items=[]
        if tool=='write': items=[(a.get('path'),a.get('content',''))]
        elif tool=='bash':
            c=a.get('command','')
            for m in HD.finditer(c):
                ls=c.rfind('\n',0,m.start())+1; host=c[ls:m.start()]
                t=re.search(r">\s*(\"[^\"]+\"|'[^']+'|[^\s;&|<]+)\s*$",host.strip()) or re.search(r"(?:cat|tee)\s+>?\s*(\"[^\"]+\"|'[^']+'|[^\s;&|<]+)",host)
                if t and '>>' not in host: items.append((t.group(1).strip('"\''),m.group(4)))
        for p,body in items:
            agg[k]['writes']+=1;agg[k]['chars']+=len(body)
            if p in seen: agg[k]['rewrites']+=1;agg[k]['rechars']+=len(body)
            seen[p]=1
for k in sorted(agg):
    a=agg[k];n=runs[k];m=P[k[0]]*0.41*1.35
    print(*k,'writes/run %.1f chars/run %d rewrites/run %.2f rewrite chars/run %d = %.1f%% of cost'%(a['writes']/n,a['chars']/n,a['rewrites']/n,a['rechars']/n,100*a['rechars']*m/costs[k]))
