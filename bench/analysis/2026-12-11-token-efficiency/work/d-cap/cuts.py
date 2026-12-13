import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from common import *
c=db()
NT=dict(c.execute("select run,count(*) from turns group by run"))
out=[]
for run,model,source,task,rep,status in c.execute("select id,model,source,task,rep,status from runs where arm='candidate' and source!='automationbench' and exp not like '%direct'").fetchall():
    calls=c.execute("select turn,idx,tool,cmd,result from calls where run=? order by turn,idx",(run,)).fetchall()
    for k,(turn,idx,tool,cmd,res) in enumerate(calls):
        m=MK.search(res or '')
        if not m: continue
        out.append(dict(run=run,model=model,source=source,task=task[:14],status=status,turn=turn,idx=idx,omitted=int(m.group(1)),log=m.group(2),cls=classify(cmd,res),rc=len(res),cmd=cmd,head=res[:300],N=NT[run],
            nxt=[(t2,i2,cm2[:300],len(r2 or ''),(r2 or '')[:200]) for t2,i2,tl2,cm2,r2 in calls[k+1:k+6]]))
json.dump(out,open('cuts.json','w'),indent=0)
print(len(out)); print(collections.Counter((e['model'],e['source'],e['cls']) for e in out))
