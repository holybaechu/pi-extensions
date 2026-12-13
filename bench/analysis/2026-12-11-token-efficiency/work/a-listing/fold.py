import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import *
c=db()
TPC={'swe-rebench':1/2.6,'shellbench':1/2.25}
CODE=re.compile(r'\.(py|java|go|rs|ts|tsx|js|jsx|kt|scala|rb|c|h|cc|cpp|hpp|cs|php|swift|vue|svelte)\b')
READ=re.compile(r'\b(cat|sed|head|tail|nl|awk|grep|rg|less|bat)\b')
NT=dict(c.execute("select run,count(*) from turns group by run").fetchall())
agg=collections.defaultdict(collections.Counter)
samples=[]
for rid,model,arm,src,cost in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source in ('shellbench','swe-rebench') and arm='candidate'").fetchall():
    g=(model,src); agg[g]['n']+=1; agg[g]['cost']+=cost
    seen=set()  # 3-line window hashes from earlier outputs
    N=NT[rid]; p=PR[model]
    for turn,cmd,res in c.execute("select turn,cmd,result from calls where run=? order by turn,idx",(rid,)):
        res=res or ''; L=res.split('\n')
        code=bool(CODE.search(cmd or '') and READ.search(cmd or ''))
        wins=[tuple(L[i:i+3]) for i in range(len(L)-2)]
        cur=set(); mark=[0]*len(L); markw=[0]*len(L)
        for i,w in enumerate(wins):
            if sum(len(x) for x in w)>=60 and all(len(x.strip())>=4 for x in w):
                if w in seen:
                    for k in range(i,i+3): mark[k]=1
                elif w in cur:
                    for k in range(i,i+3): markw[k]=1
            cur.add(w)
        seen|=set(wins)
        # removable runs: consecutive marked lines >=3 and >=120 chars
        for arr,kind in ((mark,'sess'),(markw,'within')):
            i=0
            while i<len(L):
                if arr[i]:
                    j=i
                    while j<len(L) and arr[j]: j+=1
                    ch=sum(len(x)+1 for x in L[i:j])
                    if j-i>=3 and ch>=120:
                        ch-=40  # marker
                        tok=ch*TPC[src]; dol=tok*(p['w']+p['r']*max(N-turn-2,0))
                        key=kind+('_code' if code else '')
                        agg[g][key]+=dol
                        if len(samples)<12 and not code and kind=='sess' and src=='swe-rebench': samples.append((rid,turn,(cmd or '')[:80],L[i][:80]))
                    i=j
                else: i+=1
for g in sorted(agg):
    a=agg[g]; C=a['cost']
    print(g,'n',a['n'],' '.join('%s=%.2f%%'%(k,100*a[k]/C) for k in ('within','sess','within_code','sess_code')))
for s in samples: print(s)
