# Per-task gap and counterfactual R after removing measured mechanism dollars from every run of every arm.
import pickle, math
res=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/ho-gap/mech.pkl','rb'))
def med(x): x=sorted(x); return x[len(x)//2]
SETS=[('none',[]),('-warm',['warm']),('-py3',['warm','py']),('-py3-cutnet',['warm','py','cut_n']),('-py3-cutnet-timeout',['warm','py','cut_n','to']),('+miss',['warm','py','cut_n','to','miss'])]
for db in ['ho','cf']:
  for model in ['opus','sonnet']:
    cell={}
    for rid,(R,m) in res[db].items():
        if R['model']==model and R['source']=='swe-rebench': cell.setdefault((R['task'],R['arm']),[]).append((R,m))
    tasks=sorted({t for t,a in cell})
    print(f"\n== {db} {model}")
    for name,ks in SETS:
        row=[]
        for base in ['codemode','default']:
            lr=[];md=[]
            for t in tasks:
                f=lambda arm:[m['cost']-sum(m[k] for k in ks) for R,m in cell[(t,arm)]]
                lr.append(math.log(med(f('candidate'))/med(f(base)))); md.append(sum(f('candidate'))/3-sum(f(base))/3)
            row.append(f"vs {base}: R={math.exp(sum(lr)/len(lr)):.3f} meandiff={sum(md)/len(md):+.4f}")
        print(name.ljust(22),' | '.join(row))
    print('per task (mean $ diff cand-codemode, then mechanisms in cand, then residual after all):')
    for t in tasks:
        c=[m for R,m in cell[(t,'candidate')]]; k=[m for R,m in cell[(t,'codemode')]]
        g=sum(x['cost'] for x in c)/3-sum(x['cost'] for x in k)/3
        mech={key:(sum(x[key] for x in c)-sum(x[key] for x in k))/3 for key in ['warm','py','cut_n','to','miss']}
        costs=' '.join(f"{x['cost']:.3f}" for x in c)+' | '+' '.join(f"{x['cost']:.3f}" for x in k)
        print(f"  {t[:28]:28} gap {g:+.4f} ({g/8:+.4f} of 8-task mean) ",' '.join(f"{a}={b:+.4f}" for a,b in mech.items()), f"resid {g-sum(mech.values()):+.4f}   [{costs}]")
