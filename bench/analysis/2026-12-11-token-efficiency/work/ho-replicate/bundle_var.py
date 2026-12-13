# Bundle variants from replay_{cf,ho}.pkl: without W1; with warming cost added to the denominator
import pickle, math, collections, sys
def tot(x,k): return x['d'].get(k,0)+x['d'].get(k+'_fin',0)
F={'withDocs':lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0)+x['d'].get('W1',0)+tot(x,'LG')+tot(x,'DOCS')+x['d'].get('P1nd',0),
   'noDocs':lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0)+x['d'].get('W1',0)+x['d'].get('P1',0)+tot(x,'LG'),
   'noDocs_noW1':lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0)+x['d'].get('P1',0)+tot(x,'LG')}
for W in ('cf','ho'):
    R=pickle.load(open(f'D:/Projects/epsilon/.audit/edge3/work/ho-replicate/replay_{W}.pkl','rb'))
    for m in ('opus','sonnet'):
        for b,f in F.items():
            for den in ('cost','cost+warm'):
                tasks=collections.defaultdict(lambda:[0.0,0.0])
                for x in R.values():
                    if x['model']!=m: continue
                    tasks[x['task']][0]+=x['cost']+(x['warm'] if den=='cost+warm' and W=='ho' else 0); tasks[x['task']][1]+=f(x)
                lg=[math.log(1-v[1]/v[0]) for v in tasks.values()]
                print(W,m,b,den,'geo %.2f%%'%(100*(1-math.exp(sum(lg)/len(lg)))))
