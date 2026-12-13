"""Simulate rendering path listings grouped by directory (dir line + indented basenames)."""
import sys,collections,re;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *
c=db(); NT=nturns(c)
nr=collections.Counter();tot=collections.defaultdict(float)
for run,model,arm,source,*_,cost,turns in runs(c): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
agg=collections.defaultdict(lambda:[0,0,0.0,0.0])
for run,model,arm,source,turn,tool,cmd,aj,res in c.execute("select r.id,r.model,r.arm,r.source,c.turn,c.tool,c.cmd,c.args_json,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source!='automationbench'"):
    lab,ks=classify_call(tool,cmd or '',aj or '{}')
    if 'list' not in ks: continue
    L=(res or '').split('\n')
    paths=[l for l in L if re.match(r'^\.?/?[\w.@+-]+(/[^/\s][^/]*)+$',l.strip()) and '/' in l]
    if len(paths)<5: continue
    before=sum(len(p)+1 for p in paths)
    groups=collections.OrderedDict()
    for p in paths:
        d,_,b=p.strip().rpartition('/'); groups.setdefault(d,[]).append(b)
    after=sum(len(d)+2 for d in groups)+sum(len(b)+3 for bs in groups.values() for b in bs)
    w,r=tokcost(model,before-after,turn,NT[run]); w0,r0=tokcost(model,len(res),turn,NT[run])
    a=agg[(model,arm,source)]; a[0]+=before; a[1]+=before-after; a[2]+=w+r; a[3]+=w0+r0
for g,a in sorted(agg.items()):
    n=nr[g]; avg=tot[g]/n
    print(g,f"path-list chars/run {a[0]/n:.0f}, grouped saves {a[1]/n:.0f} ({100*a[1]/max(a[0],1):.0f}%), = {100*a[2]/n/avg:.2f}% of cost; listing calls total {100*a[3]/n/avg:.1f}%")
