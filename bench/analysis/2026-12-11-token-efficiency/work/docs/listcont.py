import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
tc={}
for run,idx,co,cr,nc in c.execute("select t.run,t.idx,t.c_output,t.c_read,t.n_calls from turns t join runs r on r.id=t.run where r.source='shellbench'"): tc[(run,idx)]=(co,cr,nc)
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
A=collections.Counter()
prev=collections.defaultdict(int)
ex=[]
for run,turn,cmd,res,rc in c.execute("select c.run,c.turn,c.cmd,c.result,c.result_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    i,m,arm,task,st,cst,nt=R[run]
    L=(res or '').split('\n'); tot=sum(len(l)+1 for l in L) or 1
    lc=sum(len(l)+1 for l in L if line_class(l)=='list')
    if lc/tot>0.6 and re.search(r'(^|[ ;&|])(find|ls)[ ]',cmd or '') and not re.search(r'<<|cat >|tools\.write',cmd or ''):
        prev[run]+=1
        if prev[run]>=2:
            co,cr,nc=tc[(run,turn)]
            A[(m,arm,'n')]+=1; A[(m,arm,'turn$')]+=(co+cr)/max(nc,1); A[(m,arm,'res$')]+=rc*char_cost(m,nt,turn)
            if len(ex)<12 and arm=='candidate': ex.append((run,turn,(cmd or '')[:150]))
for k in sorted(cost):
    print(k,'2nd+ listing calls/run %.2f, issuing-turn out+read $ %.2f%%, their results %.2f%%'%(A[k+('n',)]/36,100*A[k+('turn$',)]/cost[k],100*A[k+('res$',)]/cost[k]))
for e in ex: print(e)
