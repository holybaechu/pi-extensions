"""Line-level re-show detection per run. A result line counts as re-shown if (a) its normalised content (>=30 chars)
appeared earlier in the run in any result, or (b) it sits in a window of 3 consecutive non-blank normalised lines
that appeared earlier. Grep prefixes (path:NN: / NN: / NN-) and line-number gutters are stripped first."""
import sys,collections,json,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *
PFX=re.compile(r'^(?:[\w./@+-]+[:-])?\s*\d+[:\-\t]\s?|^\s*\d+\t')
def norm(l):
    l=l.rstrip()
    m=PFX.match(l)
    if m and m.end()<len(l): l=l[m.end():]
    return l.strip()
def analyse(c,run):
    N=c.execute("select count(*) from turns where run=?",(run,)).fetchone()[0]
    seen1=set(); seen3=set(); out=[]
    for turn,idx,tool,cmd,aj,res in c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)):
        res=res or ''
        lines=res.split('\n')
        nl=[norm(l) for l in lines]
        rep=[False]*len(lines)
        nb=[i for i,x in enumerate(nl) if x]
        for i in nb:
            if len(nl[i])>=30 and nl[i] in seen1: rep[i]=True
        wins=[]
        for j in range(len(nb)-2):
            key=(nl[nb[j]],nl[nb[j+1]],nl[nb[j+2]])
            wins.append(key)
            if key in seen3:
                rep[nb[j]]=rep[nb[j+1]]=rep[nb[j+2]]=True
        for i in nb:
            if len(nl[i])>=30: seen1.add(nl[i])
        seen3.update(wins)
        repch=sum(len(lines[i])+1 for i in range(len(lines)) if rep[i])
        out.append(dict(turn=turn,idx=idx,tool=tool,cmd=cmd,aj=aj,rc=len(res),rep=min(repch,len(res)),N=N,lines=len(lines),replines=sum(rep)))
    return out
if __name__=='__main__':
    c=db()
    agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0.0,0.0]))
    tot=collections.defaultdict(float);nr=collections.Counter()
    for run,model,arm,source,task,rep,status,cost,turns in runs(c):
        g=(model,arm,source); tot[g]+=cost; nr[g]+=1
        for x in analyse(c,run):
            lab,_=classify_call(x['tool'],x['cmd'] or '',x['aj'] or '{}')
            w,r=tokcost(model,x['rep'],x['turn'],x['N'])
            a=agg[g][lab]; a[0]+=x['rc']; a[1]+=x['rep']; a[2]+=w+r
            a=agg[g]['ALL']; a[0]+=x['rc']; a[1]+=x['rep']; a[2]+=w+r
    for g in sorted(agg):
        n=nr[g]; T=tot[g]
        A=agg[g]['ALL']
        print(f"\n{g} runs={n}: result chars/run {A[0]/n:.0f}, re-shown {A[1]/n:.0f} ({100*A[1]/A[0]:.1f}%), $/run {A[2]/n:.4f} = {100*A[2]/T:.2f}% of arm cost")
        for lab,a in sorted(agg[g].items(),key=lambda z:-z[1][2]):
            if lab=='ALL' or a[2]/T<0.002: continue
            print(f"   {lab:14s} re-shown {a[1]/n:6.0f} of {a[0]/n:6.0f} chars/run ({100*a[1]/max(a[0],1):4.1f}%)  {100*a[2]/T:.2f}%")
