import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
d=collections.defaultdict(list)
for run,rc,res in c.execute("select c.run,c.result_chars,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,*_=R[run]; d[(m,arm)].append(rc)
for k in sorted(d):
    v=d[k]; n=36
    print(k,'calls',len(v),'>10k',sum(x>10000 for x in v),'>20k',sum(x>20000 for x in v),'chars in >10k calls/run %.0f'%(sum(x for x in v if x>10000)/n),'total/run %.0f'%(sum(v)/n),'max',max(v))
