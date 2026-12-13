# Under H0 (arm irrelevant), solved runs in a task-model cell are spread at random across 9 slots (3 arms x 3 reps).
# Compare observed count of cells with arm max-min >= 2 (and ==3) to expectation.
import sqlite3,itertools,math
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
cells={}
for m,t,a,s in db.execute("select model,task,arm,sum(status='solved') from runs where exp not like '%direct' group by 1,2,3"):
  src=db.execute("select source from runs where task=?",(t,)).fetchone()[0]
  cells.setdefault((m,t,src),{})[a]=s
def dist(k):
  # probability distribution of max-min of arm counts when k solved among 9 slots (hypergeometric multivariate)
  from collections import Counter
  c=Counter(); tot=math.comb(9,k)
  for a in range(4):
    for b in range(4):
      cc=k-a-b
      if 0<=cc<=3: c[max(a,b,cc)-min(a,b,cc)]+=math.comb(3,a)*math.comb(3,b)*math.comb(3,cc)
  return {d:v/tot for d,v in c.items()}
for scope in [('coding',('swe-rebench','shellbench')),('all',('swe-rebench','shellbench','automationbench'))]:
  for m in ('opus','sonnet'):
    obs2=obs3=0;exp2=exp3=0;lst=[]
    for (mm,t,src),v in cells.items():
      if mm!=m or src not in scope[1]: continue
      k=sum(v.values()); d=dist(k); sp=max(v.values())-min(v.values())
      exp2+=sum(p for dd,p in d.items() if dd>=2); exp3+=d.get(3,0)
      if sp>=2: obs2+=1; lst.append(f"{t[:14]} C{v['candidate']}D{v['default']}M{v['codemode']}")
      if sp==3: obs3+=1
    print(scope[0],m,f"cells spread>=2 obs {obs2} exp {exp2:.1f}; spread=3 obs {obs3} exp {exp3:.2f}",lst)
