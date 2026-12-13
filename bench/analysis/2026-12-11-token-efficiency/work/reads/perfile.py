import sys,collections,statistics as st;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *; from views import *
c=db(); NT=nturns(c)
nr=collections.Counter();tot=collections.defaultdict(float)
for run,model,arm,source,*_,cost,turns in runs(c): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
agg=collections.defaultdict(lambda:collections.defaultdict(float))
for run,model,arm,source,task,rep,status,cost,turns in runs(c):
    files=collections.defaultdict(lambda:[0,0.0])  # views, chars (split evenly across views in call)
    for t,i,tool,cmd,aj,res in c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)):
        v,g=call_views(tool,cmd or '',aj or '{}')
        if not v: continue
        lab,_=classify_call(tool,cmd or '',aj or '{}')
        if lab in ('test','py_write','edit'): continue
        share=len(res or '')/len(v)
        for f,s,e in v:
            files[bname(f)][0]+=1; files[bname(f)][1]+=share
            k='whole' if e is None and s in (1,None,-1) else 'ranged'
            agg[(model,arm,source)][k]+=share
    a=agg[(model,arm,source)]
    a['files']+=len(files); a['views']+=sum(x[0] for x in files.values())
    a['multi_view_files']+=sum(1 for x in files.values() if x[0]>1)
    a['max_views']=max(a['max_views'],max([x[0] for x in files.values()] or [0]))
for g,a in sorted(agg.items()):
    n=nr[g]
    if g[2]=='automationbench': continue
    tv=a['whole']+a['ranged']
    print(g,f"files viewed/run {a['files']/n:.1f}, views/run {a['views']/n:.1f}, files viewed >1x/run {a['multi_view_files']/n:.1f}, chars per file {tv/max(a['files'],1):.0f}, whole-file share of view chars {100*a['whole']/tv:.0f}%")
