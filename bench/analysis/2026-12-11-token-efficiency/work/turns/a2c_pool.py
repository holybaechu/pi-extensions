import pickle, statistics as st
runs,T=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
P={'opus':(0.2e-6,20e-6,5e-6),'sonnet':(0.1e-6,10e-6,2.5e-6)}; WO={'opus':85,'sonnet':85}; TH={'opus':0.908,'sonnet':0.741}
E1=[r for r in runs.values() if 'direct' not in r['exp']]
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','automationbench'):
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        rd=fo=fw=th=0; cost=sum(r['cost'] for r in rs); n=len(rs)
        for r in rs:
            for i,t in enumerate(T[r['id']]):
                if i==0: continue
                rd+=t['cread']*P[model][0]; fo+=70*P[model][1]; fw+=WO[model]*P[model][2]; th+=t['think_ch']*TH[model]*P[model][1]
        print(f'{model} {src:15} {arm:9} $/run {cost/n:.3f} | per-turn pool: cache-read {100*rd/cost:4.1f}% fixed-out {100*fo/cost:4.1f}% fixed-write {100*fw/cost:4.1f}% = {100*(rd+fo+fw)/cost:4.1f}% (${(rd+fo+fw)/n:.4f}/run) | visible thinking {100*th/cost:4.1f}%')
