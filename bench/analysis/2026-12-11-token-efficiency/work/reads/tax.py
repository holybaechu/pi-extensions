import sys,collections,json
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *
c=db(); N=nturns(c)
rows=[]
for run,model,arm,source,task,rep,status,cost,turns in runs(c):
    for turn,idx,tool,cmd,aj,rc,res in c.execute("select turn,idx,tool,cmd,args_json,result_chars,result from calls where run=?",(run,)):
        lab,ks=classify_call(tool,cmd or '',aj or '{}')
        w,r=tokcost(model,rc,turn,N[run])
        rows.append(dict(run=run,model=model,arm=arm,source=source,turn=turn,idx=idx,tool=tool,lab=lab,mixed=len(ks)>1,rc=rc,w=w,r=r,status=status))
json.dump(rows,open('D:/Projects/epsilon/.audit/edge3/work/reads/calls_lab.json','w'))
runcost=collections.defaultdict(float);nr=collections.Counter()
for run,model,arm,source,*_ ,cost,turns in runs(c): runcost[(model,arm,source)]+=cost; nr[(model,arm,source)]+=1
agg=collections.defaultdict(lambda:[0,0,0.0,0.0,0])
for x in rows:
    k=(x['model'],x['arm'],x['source'],x['lab'])
    a=agg[k];a[0]+=1;a[1]+=x['rc'];a[2]+=x['w'];a[3]+=x['r'];a[4]+=x['mixed']
for g in sorted(set(k[:3] for k in agg)):
    tot=runcost[g]; n=nr[g]
    print(f"\n== {g} runs={n} $/run={tot/n:.3f}")
    items=sorted([(k[3],v) for k,v in agg.items() if k[:3]==g],key=lambda z:-(z[1][2]+z[1][3]))
    s_w=sum(v[2]+v[3] for _,v in items)
    print(f"  all results: chars/run={sum(v[1] for _,v in items)/n:.0f} $/run={s_w/n:.4f} = {100*s_w/tot:.1f}%")
    for lab,v in items:
        if (v[2]+v[3])/tot<0.003: continue
        print(f"  {lab:15s} calls/run={v[0]/n:5.2f} chars/run={v[1]/n:7.0f} write$={v[2]/n:.4f} read$={v[3]/n:.4f} tot%={100*(v[2]+v[3])/tot:5.1f} mixed={v[4]}")
