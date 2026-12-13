import json,sys,statistics as st,math
from collections import defaultdict
B='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results/'
for name in sys.argv[1:]:
  d=defaultdict(list)
  for l in open(B+name+'/runs.jsonl'):
    r=json.loads(l)
    if r.get('cost_usd') is None: continue
    d[(r['source'],r['task'],r['arm'])].append(r)
  arms=sorted({k[2] for k in d})
  print('==',name,arms)
  for src in sorted({k[0] for k in d}):
    tasks=sorted({k[1] for k in d if k[0]==src})
    for a in arms:
      if a=='candidate': continue
      lr=[];sc=sa=0;tc=ta=0
      for t in tasks:
        c=d.get((src,t,'candidate'));b=d.get((src,t,a))
        if not c or not b: continue
        lr.append(math.log(st.median(x['cost_usd'] for x in c)/st.median(x['cost_usd'] for x in b)))
        sc+=sum(x['solved'] for x in c); sa+=sum(x['solved'] for x in b)
        tc+=st.median(x['turns'] for x in c); ta+=st.median(x['turns'] for x in b)
      print(f"  {src:16} cand/{a:9} R={math.exp(sum(lr)/len(lr)):.3f} n={len(lr)} solved {sc} vs {sa} turns {tc:.0f} vs {ta:.0f}")
