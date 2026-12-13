# Per baseline arm: share of the baseline's cost it would save by taking Shellmode's median where Shellmode is cheaper,
# observed vs permutation null. Shows how much of Shellmode's own advantage is above noise (what a hybrid must keep).
import sqlite3,statistics as st,random
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
d=defaultdict(list)
for m,s,t,a,c in db.execute("select model,source,task,arm,cost from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'"):
  d[(m,s,t)].append((a,c))
random.seed(3)
def sav(groups,base):
  B=S=0
  for g in groups:
    b=st.median(g[base]); c=st.median(g['candidate']); B+=b; S+=max(0,b-c)
  return S/B
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    keys=[k for k in d if k[0]==m and k[1]==s]
    obs=[]
    for k in keys:
      g=defaultdict(list)
      for a,c in d[k]: g[a].append(c)
      obs.append(g)
    out=[]
    for base in ('default','codemode'):
      o=sav(obs,base); sims=[]
      for _ in range(1000):
        gs=[]
        for k in keys:
          cs=[c for a,c in d[k]]; random.shuffle(cs); gs.append({'candidate':cs[:3],'default':cs[3:6],'codemode':cs[6:]})
        sims.append(sav(gs,base))
      out.append(f"{base}: obs {o*100:.1f}% null {sum(sims)/len(sims)*100:.1f}%")
    print(m,s[:3],' | '.join(out))
