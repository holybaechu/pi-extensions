import sys,json; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import *
c=db()
def norm(p):
    p=p.strip()
    for pre in ('/app/','./'):
        if p.startswith(pre): p=p[len(pre):]
    return p
full=collections.defaultdict(set)
for task,res in c.execute("select r.task,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    L,bl=blocks(res or '')
    for i,j in bl:
        for l in L[i:j]:
            p=norm(l)
            if p.startswith('data/') or p.startswith('output') or p.startswith('tools/'): full[task].add(p)
ev=json.load(open('st_events.json'))
T=dict(c.execute("select run,count(*) from turns group by run").fetchall())
tot=collections.defaultdict(float)
for model,arm,rid,status,t6,turn,N,pg in ev:
    if arm!='candidate': continue
    task,cost=c.execute("select task,cost from runs where id=?",(rid,)).fetchone()
    res=c.execute("select result from calls where run=? and turn=? order by idx",(rid,turn)).fetchall()
    shown=set()
    for (r,) in res:
        L,bl=blocks(r or '')
        for i,j in bl: shown|={norm(l) for l in L[i:j]}
    om=sorted(full[task]-shown)
    od=collections.Counter(p.rpartition('/')[0] for p in om)
    newd={d:n for d,n in od.items() if d not in {s.rpartition('/')[0] for s in shown}}
    txt='[head -%d: %d more paths not shown; %s]'%(N,len(om),', '.join('%s/ (%d)'%(d,n) for d,n in sorted(od.items())))
    tok=len(txt)/2.4; p=PR[model]; later=max(T[rid]-turn-2,0)
    dol=tok*(p['w']+p['r']*later)
    tot[(model,'$')]+=dol
    print(model,rid,status,t6,'N',N,'omitted',len(om),'dirs',len(od),'new dirs',len(newd),'tok %.0f $%.4f'%(tok,dol), list(newd)[:6])
arm_cost={m:c.execute("select sum(cost) from runs where source='shellbench' and arm='candidate' and model=? and exp not like '%direct'",(m,)).fetchone()[0] for m in ('opus','sonnet')}
for m in ('opus','sonnet'): print(m,'dir-summary added cost %% of SB arm: %.3f'%(100*tot[(m,'$')]/arm_cost[m]))
