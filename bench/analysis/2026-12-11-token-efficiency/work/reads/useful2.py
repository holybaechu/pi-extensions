"""Token-based usefulness: a line is USED if it holds a token (>=4 word chars, not purely common) that occurs in <=3 lines
of all results in the run (rare) and appears in a later turn's args/thinking/text. Near = +-5 lines."""
import sys,collections,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *; from lines import norm
from useful import VIEW,SRCH
TOK=re.compile(r'[A-Za-z_][A-Za-z0-9_]{3,}|\d[\d.,:/-]{2,}\d')
c=db()
agg=collections.defaultdict(lambda:[0,0,0,0])
for run,model,arm,source,task,rep,status,cost,turns in runs(c):
    T={i:(th or '')+'\n'+(tx or '') for i,th,tx in c.execute("select idx,thinking,text from turns where run=?",(run,))}
    calls=c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)).fetchall()
    for t,i,tool,cmd,aj,res in calls: T[t]=T.get(t,'')+'\n'+(cmd or '')
    maxt=max(T); later={}; acc=set()
    for t in range(maxt,-1,-1):
        later[t]=set(acc); acc|=set(TOK.findall(T.get(t,'')))
    df=collections.Counter()
    for *_,res in calls:
        for l in (res or '').split('\n'): df.update(set(TOK.findall(l)))
    for t,i,tool,cmd,aj,res in calls:
        lab,_=classify_call(tool,cmd or '',aj or '{}')
        grp='view' if lab in VIEW else 'search' if lab in SRCH else None
        if not grp: continue
        L=(res or '').split('\n'); lt=later[t]
        used=[any(df[w]<=3 and w in lt for w in TOK.findall(l)) for l in L]
        near=[False]*len(L)
        for j,u in enumerate(used):
            if u:
                for k in range(max(0,j-5),min(len(L),j+6)): near[k]=True
        a=agg[(model,source,arm,grp)]
        a[0]+=len(res or ''); a[1]+=sum(len(L[j])+1 for j in range(len(L)) if used[j]); a[2]+=sum(len(L[j])+1 for j in range(len(L)) if near[j]); a[3]+=1
print('model source arm group calls chars | rare-token-used% near5%')
for k,v in sorted(agg.items()):
    if v[3]>=10: print(*k,v[3],v[0],'|',f"{100*v[1]/v[0]:.1f} {100*v[2]/v[0]:.1f}")
