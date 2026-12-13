import sqlite3,collections,sys
sys.path.insert(0,'.')
from mycls import classify
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source from runs where exp not like '%direct' and source!='automationbench'")}
n=collections.Counter(runs.values())
agg=collections.defaultdict(lambda:collections.Counter())
for run,tool,cmd,args,rc in c.execute("select run,tool,cmd,args_json,result_chars from calls"):
    if run not in runs: continue
    agg[runs[run]][classify(tool,cmd or '',args)]+=rc
for k in sorted(agg):
    tot=sum(agg[k].values())
    print(k,'total/run',round(tot/n[k]),{a:round(b/n[k]) for a,b in agg[k].most_common()})
