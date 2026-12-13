import pickle, statistics as st
from collections import Counter
runs,T=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
LOOK={'nav','search','read','read+search','convert','py','git'}
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
bins=[0,2000,5000,8000,10240,15000,25000,50000,10**9]
for model in ('opus','sonnet'):
  for src in ('shellbench','swe-rebench'):
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        sizes=[]; tot=0
        for r in rs:
            for t in T[r['id']]:
                for c in t['calls']:
                    if c['prim'] in LOOK: sizes.append(c['res_ch'])
        h=Counter()
        for s in sizes:
            for i in range(len(bins)-1):
                if bins[i]<=s<bins[i+1]: h[i]+=1
        n=len(rs)
        print(f'{model} {src:11} {arm:9} look calls/run {len(sizes)/n:4.1f} look result ch/run {sum(sizes)/n:6.0f} median {st.median(sizes):5.0f} | '+' '.join(f'<{bins[i+1]//1000}k:{h[i]/n:.2f}' for i in range(len(bins)-1)))
