exec(open('load.py').read())
def lin(xs,ys):
    mx,my=st.mean(xs),st.mean(ys); b=sum((x-mx)*(y-my) for x,y in zip(xs,ys))/sum((x-mx)**2 for x in xs); return my-b*mx,b
for m in ('opus','sonnet'):
  po,pw,pr,pi=[p/1e6 for p in P[m]]
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        cost=st.mean(runs[x]['cost'] for x in R)
        rd=[t['cr']*pr for x in R for t in turns[x] if t['idx']>0]
        # fixed output: single call turns w/o thinking/text
        xs=[];ys=[]
        for x in R:
            for t in turns[x]:
                if t['n']==1 and t['th']==0 and t['tx']==0 and t['cc']: xs.append(t['cc']); ys.append(t['out'])
        a0,b=lin(xs,ys) if len(xs)>5 else (float('nan'),0)
        pool=st.mean(sum(t['cr']*pr for t in turns[x] if t['idx']>0) for x in R)
        fin=[ (t['cost'], t['out']*po) for x in R for t in turns[x] if not calls.get((x,t['idx'])) and t['idx']==len(turns[x])-1]
        multi=sum(1 for x in R for t in turns[x] if t['n']>1)/sum(1 for x in R for t in turns[x] if t['n']>=1)
        v=st.mean(rd)+a0*po+85*pw
        print(f"{m} {s} {a[:4]} n={len(R)} cost={cost:.4f} meanread/turn={st.mean(rd):.4f} fixout={a0:.0f}tok(n={len(xs)}) removed-turn=${v:.4f} ({100*v/cost:.1f}%) readpool={pool:.4f}({100*pool/cost:.1f}%) final=${st.mean(f[0] for f in fin):.4f}({100*st.mean(f[0] for f in fin)/cost:.1f}%) finalout {100*st.mean(f[1] for f in fin)/cost:.1f}% multi-call turns {100*multi:.1f}%")
