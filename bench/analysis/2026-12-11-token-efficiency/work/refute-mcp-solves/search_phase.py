import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ans={'hr-5058':'ss_discipline','marketing-1135':'ss_ptnr'}
tot=collections.Counter();srch=collections.Counter();allc=collections.Counter()
for m,s in c.execute("select model||arm,sum(cost) from runs where source='automationbench' group by 1"):allc[m]=s
for rid,model,arm,task,st,cost in c.execute("select id,model,arm,task,status,cost from runs where task in ('hr-5058','marketing-1135') order by model,arm,task"):
    calls=c.execute("select turn,cmd,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    gs=[t for t,cmd,res in calls if 'google_sheets' in (cmd or '') or 'google_sheets' in (res or '')[:0]]
    # direct arm: tool name in calls.tool
    gs+= [t for (t,) in c.execute("select turn from calls where run=? and tool like '%google_sheets%'",(rid,))]
    found=[t for t,cmd,res in calls if ans[task] in (res or '')]
    if not gs: first=None
    else: first=min(gs)
    turns=c.execute("select idx,cost from turns where run=? order by idx",(rid,)).fetchall()
    last=(min(found)) if found else (max(t for t,_ in turns)-1)
    ph=sum(co for i,co in turns if first is not None and first<=i<=last)
    k=model+arm; tot[k]+=cost; srch[k]+=ph
    print(rid,model,arm,task,st,'cost %.3f search %.3f first %s found %s last %s'%(cost,ph,first,min(found) if found else None,last))
for k in tot: print(k,'hr+mkt cost %.3f search %.3f  arm AB total %.3f  search share %.1f%%'%(tot[k],srch[k],allc[k],100*srch[k]/allc[k]))
