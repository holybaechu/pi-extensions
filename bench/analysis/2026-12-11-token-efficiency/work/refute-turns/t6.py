exec(open('load.py').read())
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    byt=collections.defaultdict(list)
    for rid,r in runs.items():
        if r['model']==m and r['source']==s: byt[r['task']].append(r)
    gaps=[];gaps_own=[];costs=[]
    for tk,L in byt.items():
        C=[x for x in L if x['arm']=='candidate']
        S=[x['turns'] for x in L if x['status']=='solved']; So=[x['turns'] for x in C if x['status']=='solved']
        for x in C:
            costs.append(x['cost'])
            gaps.append(max(0,x['turns']-min(S)) if S else 0)
            gaps_own.append(max(0,x['turns']-min(So)) if So else 0)
    print(m,s,'cand runs',len(costs),'clip to min solved (any arm) %.2f turns/run; own-arm %.2f'%(st.mean(gaps),st.mean(gaps_own)))
