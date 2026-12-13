import pickle, statistics as st
from collections import defaultdict
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
P = {'opus':dict(out=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(out=10e-6,w=2.5e-6,r=0.1e-6)}
WO = {'opus':85,'sonnet':85}; FO=70
THK = {'opus':0.908,'sonnet':0.741}
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
def val(model, r, k):
    """value of removing k turns from run r: cheapest = the k turns whose removal saves most? use mean of turns 1..n-1 context"""
    ts=T[r['id']][1:]
    pr=P[model]
    if not ts or k<=0: return 0,0
    ctx=st.mean(t['cread'] for t in ts); th=st.mean(t['think_ch'] for t in ts)
    lo=k*(ctx*pr['r']+FO*pr['out']+WO[model]*pr['w']); hi=lo+k*th*THK[model]*pr['out']
    return lo,hi
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    rs=[r for r in E1 if r['model']==model and r['source']==src]
    tasks=sorted({r['task'] for r in rs})
    by=defaultdict(list)
    for r in rs: by[(r['task'],r['arm'])].append(r)
    cand_cost=st.mean(r['cost'] for r in rs if r['arm']=='candidate')
    out=[]
    for other in ('default','codemode','minsolved','minsolved_cand'):
        lo=hi=0; n=0; dturn=0
        for t in tasks:
            if other.startswith('minsolved'):
                pool=[r for r in rs if r['task']==t and r['status']=='solved' and (other=='minsolved' or r['arm']=='candidate')]
                if not pool: continue
                tgt=min(r['turns'] for r in pool)
            else: tgt=st.mean(r['turns'] for r in by[(t,other)])
            for r in by[(t,'candidate')]:
                k=max(0,r['turns']-tgt); a,b=val(model,r,k); lo+=a; hi+=b; n+=1; dturn+=k
        print(f'{model} {src:11} cand -> {other:15} runs {n:2d} turns removed/run {dturn/n:5.2f}  saving $/run {lo/n:.4f}-{hi/n:.4f} = {100*lo/n/cand_cost:.1f}-{100*hi/n/cand_cost:.1f}% of cand ${cand_cost:.3f}')
    # within-task slope of cost on turns, candidate only and all arms
    for armset in (('candidate',),('candidate','default','codemode')):
        xs=[];ys=[]
        for t in tasks:
            g=[r for r in rs if r['task']==t and r['arm'] in armset]
            mt=st.mean(r['turns'] for r in g); mc=st.mean(r['cost'] for r in g)
            for r in g: xs.append(r['turns']-mt); ys.append(r['cost']-mc)
        b=sum(x*y for x,y in zip(xs,ys))/sum(x*x for x in xs)
        print(f'   within-task slope $/turn ({"+".join(a[:4] for a in armset)}): {b:.4f}')
