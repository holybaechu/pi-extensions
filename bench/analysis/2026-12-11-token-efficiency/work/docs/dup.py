import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
calls=collections.defaultdict(list)
for run,turn,cmd,res in c.execute("select c.run,c.turn,c.cmd,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,cmd or '',res or ''))
A=collections.Counter(); ex=collections.defaultdict(list)
for run,cl in calls.items():
    i,m,arm,task,status,cst,nt=R[run]
    seen=set()
    for turn,cmd,res in cl:
        w=char_cost(m,nt,turn)
        cur=set()
        caplog=bool(re.search(r'/tmp/pi-',cmd))
        for l in res.split('\n'):
            s=l.strip()
            if len(s)<25: continue
            k=line_class(l)
            if s in seen:
                A[(m,arm,'dup_'+k)]+=(len(l)+1)*w
                if caplog: A[(m,arm,'dup_caplog')]+=(len(l)+1)*w
                if len(ex[(m,arm)])<3000: ex[(m,arm)].append((run,turn,k,s[:100]))
            cur.add(s)
        seen|=cur
for k in sorted(cost):
    tot=sum(v for kk,v in A.items() if kk[:2]==k and kk[2]!='dup_caplog')
    print(k,'dup total %.2f%%'%(100*tot/cost[k]),' '.join('%s=%.2f%%'%(kk[2],100*v/cost[k]) for kk,v in sorted(A.items()) if kk[:2]==k))
import random; random.seed(5)
for e in random.sample(ex[('opus','candidate')],15): print(e)
