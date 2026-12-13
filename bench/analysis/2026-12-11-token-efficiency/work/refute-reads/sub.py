import sqlite3,collections,re,sys
sys.path.insert(0,'.')
from mycls import classify,strip_hd
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(5e-6,0.2e-6),'sonnet':(2.5e-6,0.1e-6)}
K={'swe-rebench':2.6,'shellbench':2.25}
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench' and arm='candidate'")}
N=dict(c.execute("select run,count(*) from turns group by run"))
tot=collections.Counter(); agg=collections.defaultdict(collections.Counter)
for rid,(m,a,s,cost) in runs.items(): tot[(m,s)]+=cost
for run,turn,tool,cmd,args,rc in c.execute("select run,turn,tool,cmd,args_json,result_chars from calls"):
    if run not in runs: continue
    m,a,s,cost=runs[run]; w,r=PR[m]; k=K[s]
    lab=classify(tool,cmd or '',args)
    if lab=='view':
        s2=strip_hd(cmd)
        whole=bool(re.search(r'(^|[;&|\n]\s*|do\s+)cat\s+(?!-)[^|;&\n]*(?=$|[;&\n]|\|\|)',s2,re.M)) and not re.search(r'cat\s[^|;\n]*\|\s*(head|tail|sed|grep|awk)',s2)
        lab='view-whole' if whole else 'view-range'
        if re.search(r'\b(grep|rg)\b',s2): lab+='+grep'
    agg[(m,s)][lab]+=rc/k*(w+r*max(N[run]-turn-2,0))
for key in sorted(agg): print(key,{a:'%.1f%%'%(100*b/tot[key]) for a,b in agg[key].most_common(8)})
