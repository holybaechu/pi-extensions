import json,os,math,statistics as st
from collections import defaultdict
B='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/results/'
def load(exp):
    d=defaultdict(lambda: defaultdict(list))
    for l in open(B+exp+'/runs.jsonl'):
        r=json.loads(l)
        if r.get('source')!='swe-rebench' or r.get('cost_usd') is None: continue
        d[r['arm']][r['task']].append(r['cost_usd'])
    return d
for model in ['opus','sonnet']:
    cd=load(f'ab-heldout-{model}-5-5-codemode-default'); code=cd['codemode']; tasks=sorted(code)
    rows=[]
    for exp in sorted(os.listdir(B)):
        if not (exp.startswith(f'ab-heldout-{model}') or (model=='sonnet' and exp.startswith('aa-heldout'))): continue
        d=load(exp)
        for arm in d:
            if arm in('codemode',) : continue
            if arm=='default' and 'codemode-default' not in exp: continue
            if all(t in d[arm] for t in tasks): rows.append((exp[11:30]+':'+arm[:4],[st.median(d[arm][t])/st.median(code[t]) for t in tasks]))
    print('==',model,' '.join(t[:10] for t in tasks))
    for name,r in rows: print(f'{name:32s}',' '.join(f'{x:10.2f}' for x in r))
    sm=[st.median([r[i] for n,r in rows if 'defa' not in n]) for i in range(8)]
    print('7-arm median ratio            ',' '.join(f'{x:10.2f}' for x in sm),' geo',round(math.exp(st.mean(map(math.log,sm))),3))
    print('codemode reps',[ [round(x,3) for x in code[t]] for t in tasks])
