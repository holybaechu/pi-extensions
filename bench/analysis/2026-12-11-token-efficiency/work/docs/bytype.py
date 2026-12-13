import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
H=re.compile(r'^\s*(?:={2,}|-{2,}|#{2,}|\*{3,})\s*(?:FILE:?\s*)?(\S.*?\.([A-Za-z0-9]{2,5}))\s*(?:={2,}|-{2,}|#{2,})?\s*$')
A=collections.Counter()
for run,turn,res in c.execute("select c.run,c.turn,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,task,st,cst,nt=R[run]; w=char_cost(m,nt,turn)
    cur='(no header)'
    for l in (res or '').split('\n'):
        mm=H.match(l)
        if mm: cur=mm.group(2).lower(); continue
        k=line_class(l)
        if k=='list': A[(m,arm,'(listing)')]+=(len(l)+1)*w; continue
        A[(m,arm,cur)]+=(len(l)+1)*w
for k in sorted(cost):
    items=sorted(((kk[2],v) for kk,v in A.items() if kk[:2]==k),key=lambda x:-x[1])
    print(k,' '.join('%s=%.1f%%'%(x,100*v/cost[k]) for x,v in items[:14]))
