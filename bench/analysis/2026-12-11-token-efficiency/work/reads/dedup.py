"""Simulate deterministic dedup: in each result, a maximal block of >=MINL consecutive lines whose every 3-line window
(raw lines, rstrip, blanks included) appeared in an earlier result of the run, and >=MINC chars, is replaced by a 70-char marker."""
import sys,collections,json
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import classify_call
def sim(c,run,MINL,MINC):
    N=c.execute("select count(*) from turns where run=?",(run,)).fetchone()[0]
    seen=set(); saved=[]
    for turn,idx,tool,cmd,aj,res in c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)):
        L=[l.rstrip() for l in (res or '').split('\n')]
        W=[(L[j],L[j+1],L[j+2]) for j in range(len(L)-2)]
        cov=[False]*len(L)
        for j,w in enumerate(W):
            if w in seen and any(x.strip() for x in w): cov[j]=cov[j+1]=cov[j+2]=True
        # blocks
        s=0; ch=0; j=0
        while j<len(L):
            if cov[j]:
                k=j
                while k<len(L) and cov[k]: k+=1
                blk=sum(len(x)+1 for x in L[j:k])
                if k-j>=MINL and blk>=MINC: ch+=blk-70
                j=k
            else: j+=1
        seen.update(W)
        if ch>0:
            w,r=tokcost(c.execute("select model from runs where id=?",(run,)).fetchone()[0],ch,turn,N)
            lab,_=classify_call(tool,cmd or '',aj or '{}')
            saved.append((lab,ch,w+r))
    return saved
if __name__=='__main__':
    c=db()
    nr=collections.Counter();tot=collections.defaultdict(float)
    for run,model,arm,source,*_,cost,turns in runs(c,"r.exp not like '%direct' or r.arm='direct'"): tot[(model,arm,source)]+=cost;nr[(model,arm,source)]+=1
    for MINL,MINC in ((3,150),(5,300),(10,600)):
        agg=collections.defaultdict(lambda:[0,0.0,collections.Counter()])
        for run,model,arm,source,*_ in runs(c,"r.exp not like '%direct'"):
            for lab,ch,d in sim(c,run,MINL,MINC):
                a=agg[(model,arm,source)]; a[0]+=ch; a[1]+=d; a[2][lab]+=d
        print(f"--- MINL={MINL} MINC={MINC}")
        for g,a in sorted(agg.items()):
            n=nr[g]; avg=tot[g]/n
            print(g,f"elided chars/run {a[0]/n:.0f}  saving {100*a[1]/n/avg:.2f}%  top {[(k,round(100*v/n/avg,2)) for k,v in a[2].most_common(3)]}")
