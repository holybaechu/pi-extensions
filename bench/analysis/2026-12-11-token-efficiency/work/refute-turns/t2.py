exec(open('load.py').read())
# paired per-task decomposition of turns by kind
K=['look','edit','test','run','git','final']
agg=collections.defaultdict(lambda: collections.defaultdict(list))  # (model,source,arm,task)->kind counts per run
for rid,r in runs.items():
    cnt=collections.Counter(turn_kind(rid,t) for t in turns[rid])
    agg[(r['model'],r['source'],r['arm'])][r['task']].append(cnt)
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    means={}
    for a in ('candidate','default','codemode'):
        d=agg[(m,s,a)]; tasks=sorted(d)
        means[a]={k:st.mean([st.mean([c[k] for c in d[tk]]) for tk in tasks]) for k in K}
    print(m,s,' '.join(f"{a[:4]}:"+'/'.join(f"{k}={means[a][k]:.2f}" for k in K)+f" tot={sum(means[a].values()):.2f}" for a in means))
    for b in ('default','codemode'):
        print('   cand-',b,' '.join(f"{k}{means['candidate'][k]-means[b][k]:+.2f}" for k in K))
