import json,collections,math,statistics as st
B='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results/ab-heldout-%s-5-5-output-cap/runs.jsonl'
for m in ('opus','sonnet'):
  rows=[json.loads(l) for l in open(B%m)]
  g=collections.defaultdict(list)
  for r in rows: g[(r['source'],r['task'],r['arm'])].append(r)
  for src in ('swe-rebench','shellbench','automationbench'):
    tasks=sorted({t for s,t,a in g if s==src}); lr=[]; tc={'baseline':0,'candidate':0}; sv={'baseline':0,'candidate':0}; tu={'baseline':[],'candidate':[]}
    for t in tasks:
      med={a:st.median(r['cost_usd'] for r in g[(src,t,a)]) for a in ('baseline','candidate')}
      lr.append(math.log(med['candidate']/med['baseline']))
      for a in tc:
        tc[a]+=sum(r['cost_usd'] for r in g[(src,t,a)]); sv[a]+=sum(bool(r['solved']) for r in g[(src,t,a)]); tu[a]+=[r['turns'] for r in g[(src,t,a)]]
    print(m,src,'R=%.3f'%math.exp(sum(lr)/len(lr)),'sum ratio %.3f'%(tc['candidate']/tc['baseline']),'solved',sv,'turns',round(st.mean(tu['baseline']),1),round(st.mean(tu['candidate']),1))
