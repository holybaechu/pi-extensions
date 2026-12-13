import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
STY=re.compile(r'<style.*?</style>|<script.*?</script>',re.S|re.I)
TAG=re.compile(r'<[^>]{1,400}>')
A=collections.Counter(); cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
ex=[]
for run,turn,res in c.execute("select c.run,c.turn,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct'"):
    i,m,arm,task,status,cost_,nt=R[run]; w=char_cost(m,nt,turn)
    res=res or ''
    if '<' not in res: continue
    a=len(res); b=len(STY.sub(' ',res)); d=len(TAG.sub(' ',STY.sub(' ',res)))
    A[(m,arm,'style')]+=(a-b)*w; A[(m,arm,'tags')]+=(b-d)*w
    if a-d>3000 and len(ex)<4: ex.append((run,turn,a,d))
for k in sorted(cost):
    print(k,'style %.2f%% tags %.2f%%'%(100*A[k+('style',)]/cost[k],100*A[k+('tags',)]/cost[k]))
print(ex)
