import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import *
c=db()
LH=re.compile(r'\b(find|ls|tree|git ls-files|rg --files|fd)\b[^|;&\n]*\|\s*head\s+(?:-n\s*)?-?(\d+)')
agg=collections.defaultdict(lambda: collections.Counter())
ev=[]
for rid,model,arm,src,status in c.execute("select id,model,arm,source,status from runs where exp not like '%direct' and source='shellbench'").fetchall():
    a=agg[(model,arm)]; a['runs']+=1
    calls=c.execute("select turn,idx,cmd,result,args_json from calls where run=? order by turn,idx",(rid,)).fetchall()
    for turn,idx,cmd,res,aj in calls:
        s=(cmd or '')+' '+(aj or '' if arm=='codemode' else '')
        for m in LH.finditer(s):
            N=int(m.group(2)); a['listhead']+=1
            L,bl=blocks(res or '')
            npl=max([j-i for i,j in bl] or [0])
            if N>=20 and abs(npl-N)<=1: a['exactN']+=1; ev.append((model,arm,rid,status,turn,N))
            if N>=50: a['listhead50']+=1
for k in sorted(agg):
    a=agg[k]; print(k,'runs',a['runs'],'listing heads/run %.2f  exact-N(N>=20)/run %.2f  N>=50 heads/run %.2f'%(a['listhead']/a['runs'],a['exactN']/a['runs'],a['listhead50']/a['runs']))
import json; json.dump(ev,open('st_events.json','w'))
