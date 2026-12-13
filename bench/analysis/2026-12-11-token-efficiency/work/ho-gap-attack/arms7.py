import json,glob,math,statistics as st,os
from collections import defaultdict
B='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results/'
def load(exp):
    d=defaultdict(lambda: defaultdict(list))
    for l in open(B+exp+'/runs.jsonl'):
        r=json.loads(l)
        if r.get('source')!='swe-rebench' or r.get('cost_usd') is None: continue
        d[r['arm']][r['task']].append((r['cost_usd'],r.get('solved'),r.get('turns'),r['settings'].get('shellmode')))
    return d
for model in ['opus','sonnet']:
    cd=load(f'ab-heldout-{model}-5-5-codemode-default')
    code=cd['codemode']
    print('==',model,'arms in codemode-default:',list(cd.keys()))
    for exp in sorted(os.listdir(B)):
        if not exp.startswith(f'ab-heldout-{model}') and not (model=='sonnet' and exp.startswith('aa-heldout')): continue
        d=load(exp)
        for arm,tasks in d.items():
            if arm in('codemode','default'): continue
            ts=[t for t in tasks if t in code]
            if len(ts)<8: continue
            lr=[math.log(st.median(x[0] for x in tasks[t])/st.median(x[0] for x in code[t])) for t in ts]
            mean=st.mean(st.mean(x[0] for x in tasks[t]) for t in ts)
            solved=sum(bool(x[1]) for t in ts for x in tasks[t]); n=sum(len(tasks[t]) for t in ts)
            turns=st.mean(x[2] for t in ts for x in tasks[t] if x[2] is not None)
            print(f'{exp[11:]:40s} {arm:10s} {tasks[ts[0]][0][3][:7] if tasks[ts[0]][0][3] else "-"} R_vs_code {math.exp(st.mean(lr)):.3f} mean$ {mean:.4f} solved {solved}/{n} turns {turns:.1f} ', ' '.join(f'{math.exp(x):.2f}' for x in lr))
    print('codemode mean', st.mean(st.mean(x[0] for x in code[t]) for t in code))
