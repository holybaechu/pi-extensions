# Ceiling of "Shellmode gets the cheaper other arm's cost on every task where it is dearer", and the same under a
# permutation null (runs shuffled across the 3 arms within a task), to see how much of the ceiling is noise.
import sqlite3,statistics as st,random,math
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
d=defaultdict(list)
for m,s,t,a,c in db.execute("select model,source,task,arm,cost from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'"):
  d[(m,s,t)].append((a,c))
def stat(groups):
  # groups: {arm:[costs]} -> (cand median, min(other medians))
  c=st.median(groups['candidate']); o=min(st.median(groups['default']),st.median(groups['codemode']))
  return c,o
random.seed(1)
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    keys=[k for k in d if k[0]==m and k[1]==s]
    C=O=0; lr=[]
    for k in keys:
      g=defaultdict(list)
      for a,c in d[k]: g[a].append(c)
      c,o=stat(g); C+=c; O+=min(c,o); lr.append(math.log(min(c,o)/c))
    obs=1-O/C; obsR=math.exp(sum(lr)/len(lr))
    sims=[];simsR=[]
    for _ in range(2000):
      C2=O2=0; lr2=[]
      for k in keys:
        cs=[c for a,c in d[k]]; random.shuffle(cs)
        g={'candidate':cs[0:3],'default':cs[3:6],'codemode':cs[6:9]}
        c,o=stat(g); C2+=c; O2+=min(c,o); lr2.append(math.log(min(c,o)/c))
      sims.append(1-O2/C2); simsR.append(math.exp(sum(lr2)/len(lr2)))
    sims.sort(); simsR.sort()
    print(f"{m} {s[:3]}: oracle saving {obs*100:.1f}% of sum of cand medians (R {obsR:.3f}); null mean {sum(sims)/len(sims)*100:.1f}% [p05 {sims[100]*100:.1f}, p95 {sims[1900]*100:.1f}]; null R {sum(simsR)/len(simsR):.3f}")
