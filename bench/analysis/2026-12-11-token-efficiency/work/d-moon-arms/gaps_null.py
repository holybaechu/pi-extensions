# How many tasks show a >=10% candidate-vs-arm median gap, observed vs a permutation null (no arm effect).
import sqlite3,statistics as st,random,math
from collections import defaultdict
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
d=defaultdict(list); S=defaultdict(int); M=defaultdict(float); N=defaultdict(int)
for m,s,t,a,c,stt in db.execute("select model,source,task,arm,cost,status from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'"):
  d[(m,s,t)].append((a,c)); S[(m,s,a)]+= stt=='solved'; M[(m,s,a)]+=c; N[(m,s,a)]+=1
for k in sorted(S): print('solved',k,S[k],'of',N[k],'mean $%.4f'%(M[k]/N[k]))
random.seed(2)
def count(groups_by_task):
  n=0
  for g in groups_by_task:
    c=st.median(g['candidate'])
    for a in ('default','codemode'):
      r=c/st.median(g[a]); n+= (r>=1.10 or r<=1/1.10)
  return n
for m in ('opus','sonnet'):
  keys=[k for k in d if k[0]==m]
  obs=[]
  for k in keys:
    g=defaultdict(list)
    for a,c in d[k]: g[a].append(c)
    obs.append(g)
  o=count(obs); sims=[]
  for _ in range(2000):
    gs=[]
    for k in keys:
      cs=[c for a,c in d[k]]; random.shuffle(cs); gs.append({'candidate':cs[:3],'default':cs[3:6],'codemode':cs[6:]})
    sims.append(count(gs))
  sims.sort()
  print(m,'cells with >=10% gap (40 = 20 tasks x 2 baselines): observed',o,'null mean %.1f p05 %d p95 %d'%(sum(sims)/len(sims),sims[100],sims[1900]))
