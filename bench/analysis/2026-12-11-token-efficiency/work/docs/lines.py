import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
import sys
c=conn()
R={r[0]:r for r in runs(c)}
agg=collections.defaultdict(lambda: collections.Counter())
runcost=collections.Counter(); nruns=collections.Counter()
samples=collections.defaultdict(list)
import random; random.seed(1)
for rid,(i,m,arm,task,st,cost,nt) in R.items():
    runcost[(m,arm)]+=cost; nruns[(m,arm)]+=1
for run,turn,tool,res in c.execute("select c.run,c.turn,c.tool,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,task,st,cost,nt=R[run]
    w=char_cost(m,nt,turn)
    for l in (res or '').split('\n'):
        k=line_class(l)
        agg[(m,arm)][k]+=(len(l)+1)*w
        agg[(m,arm)][k+'_ch']+=len(l)+1
        if random.random()<0.002: samples[k].append(l[:140])
for key in sorted(agg):
    a=agg[key]; tot=sum(v for k,v in a.items() if not k.endswith('_ch'))
    print(key,'runs',nruns[key],'cost/run %.4f'%(runcost[key]/nruns[key]),'result$/run %.4f = %.1f%%'%(tot/nruns[key],100*tot/runcost[key]))
    for k in ['list','grep','hdr','content','markup','pdfraw','binary','blank']:
        print('   %-8s $/run %.4f  %5.1f%%  chars/run %7.0f'%(k,a[k]/nruns[key],100*a[k]/runcost[key],a[k+'_ch']/nruns[key]))
if len(sys.argv)>1:
  for k,v in samples.items():
    print('#####',k)
    for l in v[:25]: print('   ',repr(l))
