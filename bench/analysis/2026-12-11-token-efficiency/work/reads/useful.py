"""Usefulness approx: a result line (normalised, >=15 chars) is USED if its text appears verbatim in a LATER turn's
call arguments, thinking or text. A line is NEAR if within +-K lines of a used line in the same result.
Share of chars of view/search results that are used / near-used."""
import sys,collections
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *; from lines import norm
VIEW={'cat','cat_n','cat_multi','cat_stdin','sed_range','headtail','headtail_multi','awk_range','pi_read','pi_read_range'}
SRCH={'grep','grep_ctx','grep_files'}
c=db()
agg=collections.defaultdict(lambda:[0,0,0,0,0])
for run,model,arm,source,task,rep,status,cost,turns in runs(c):
    T={i:(th or '')+'\n'+(tx or '') for i,th,tx in c.execute("select idx,thinking,text from turns where run=?",(run,))}
    calls=c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)).fetchall()
    for t,i,tool,cmd,aj,res in calls: T[t]=T.get(t,'')+'\n'+(cmd or '')
    maxt=max(T) if T else 0
    later={}; acc=''
    for t in range(maxt,-1,-1):
        later[t]=acc; acc=T.get(t,'')+'\n'+acc
    for t,i,tool,cmd,aj,res in calls:
        lab,_=classify_call(tool,cmd or '',aj or '{}')
        grp='view' if lab in VIEW else 'search' if lab in SRCH else None
        if not grp: continue
        L=(res or '').split('\n'); n=[norm(x) for x in L]
        lt=later[t]
        used=[len(x)>=15 and x in lt for x in n]
        for K,slot in ((5,2),(15,3)):
            near=[False]*len(L)
            for j,u in enumerate(used):
                if u:
                    for k in range(max(0,j-K),min(len(L),j+K+1)): near[k]=True
            agg[(model,source,arm,grp)][slot]+=sum(len(L[j])+1 for j in range(len(L)) if near[j])
        agg[(model,source,arm,grp)][0]+=len(res or '')
        agg[(model,source,arm,grp)][1]+=sum(len(L[j])+1 for j in range(len(L)) if used[j])
        agg[(model,source,arm,grp)][4]+=1
print('model source arm group calls chars | used% near5% near15%')
for k,v in sorted(agg.items()):
    print(*k,v[4],v[0],'|',f"{100*v[1]/v[0]:.1f} {100*v[2]/v[0]:.1f} {100*v[3]/v[0]:.1f}")
