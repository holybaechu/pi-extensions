# Mid-session tool re-registration (system message with toolsAdded after the first request): count, size, position, by arm/source
import sys,json,os; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from lib import *
c=con()
agg=collections.defaultdict(lambda:[0,0,0,0,collections.Counter()])
for r in runs(c,"1=1"):
    s=r['session']
    if not s or not os.path.exists(s): continue
    L=[json.loads(l) for l in open(s,encoding='utf-8')]
    nassist=0; first=True; k=(r['model'],r['source'],r['arm'])
    a=agg[k]; a[0]+=1
    for e in L:
        m=e.get('message',{})
        if m.get('role')=='assistant': nassist+=1
        if m.get('role')=='system' and m.get('toolsAdded') is not None:
            if first and 'sections' in m: first=False; continue
            a[1]+=1; ch=len(json.dumps(m.get('toolsAdded')))+len(json.dumps(m.get('toolsRemoved',[]))); a[2]+=ch; a[4][nassist]+=1
for k,a in sorted(agg.items()): print(k,'runs',a[0],'mid-session tool changes',a[1],'avg json chars %.0f'%(a[2]/max(1,a[1])),'after assistant msg #',dict(a[4].most_common(4)))
