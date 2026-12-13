import pickle, math, sys
res=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/ho-gap/mech.pkl','rb'))
KEYS=['cost','turns','calls','out','write','read','prefix','warm','argc','think','resc','py','npy','cut_g','cut_n','ncut','nre','to','nto','miss','fused','e2t','cd','turnbase','final']
src=sys.argv[1] if len(sys.argv)>1 else 'swe-rebench'
for db in ['ho','cf']:
  for model in ['opus','sonnet']:
    cell={}
    for rid,(R,m) in res[db].items():
        if R['model']!=model or R['source']!=src: continue
        cell.setdefault((R['task'],R['arm']),[]).append(m)
    tasks=sorted({t for t,a in cell})
    def tm(arm,k): return [sum(x[k] for x in cell[(t,arm)])/len(cell[(t,arm)]) for t in tasks]
    print(f"\n== {db} {model} {src} ({len(tasks)} tasks, task-balanced means)")
    print('key'.ljust(9),''.join(a.rjust(11) for a in ['cand','codem','default','c-cm','c-def']))
    S=sum(tm('candidate','cost'))/len(tasks)
    for k in KEYS:
        v={a:sum(tm(a,k))/len(tasks) for a in ['candidate','codemode','default']}
        fmt=(lambda x:f"{x:11.4f}") if abs(v['candidate'])<50 else (lambda x:f"{x:11.0f}")
        print(k.ljust(9),''.join(fmt(v[a]) for a in ['candidate','codemode','default']),fmt(v['candidate']-v['codemode']),fmt(v['candidate']-v['default']),
              (f"  [{100*(v['candidate']-v['codemode'])/S:+.1f}% / {100*(v['candidate']-v['default'])/S:+.1f}%]" if k in ('cost','out','write','read','prefix','warm','py','cut_g','cut_n','to','miss','final') else ''))
    # geomean of median ratios
    def med(x): x=sorted(x); return x[len(x)//2]
    for base in ['codemode','default']:
        lr=[math.log(med([x['cost'] for x in cell[(t,'candidate')]])/med([x['cost'] for x in cell[(t,base)]])) for t in tasks]
        print(f"R vs {base}: {math.exp(sum(lr)/len(lr)):.3f}  per task:",' '.join(f"{t.split('__')[-1][:10]}:{math.exp(l):.2f}" for t,l in zip(tasks,lr)))
