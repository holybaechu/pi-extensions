import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from common import *
c=db()
rows=c.execute("select r.id,r.model,r.arm,r.source,r.task,k.turn,k.tool,k.cmd,k.args_json,k.result from calls k join runs r on r.id=k.run where r.source!='automationbench' and r.exp not like '%direct'").fetchall()
agg=collections.defaultdict(lambda: collections.defaultdict(lambda:[0,0,0]))
big=[]
for id,m,arm,src,task,turn,tool,cmd,aj,res in rows:
    res=res or ''
    if tool=='read':
        try: cmd='read '+json.loads(aj).get('path','')
        except Exception: pass
    if tool in ('edit','write'): continue
    B=len(res.encode()); L=res.count('\n')+1
    if MK.search(res): k='CUT'
    else: k=classify(cmd,res,tool)
    a=agg[(m,src,arm)][k]; a[0]+=1
    if B>10240 or L>256:
        a[1]+=1; a[2]+=B
        big.append(dict(run=id,model=m,arm=arm,source=src,task=task[:14],turn=turn,cls=k,B=B,L=L,cmd=(cmd or '')[:200]))
json.dump(big,open('big.json','w'),indent=0)
for g in sorted(agg):
    print(g, {k:tuple(v) for k,v in sorted(agg[g].items(), key=lambda x:-x[1][2]) if v[1]})
