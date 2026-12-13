import pickle, statistics as st
from collections import defaultdict
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
G = {'nav':'nav','search':'search','read':'read','read+search':'read+search','py':'convert/py','convert':'convert/py','git':'git',
     'edit':'edit','edit+test':'edit+test','test':'test','install':'misc','fs':'misc','other':'misc','noop':'misc','textonly':'misc','final':'final','mcp':'misc'}
order = ['nav','search','read','read+search','convert/py','git','edit','edit+test','test','misc','final']
E1 = [r for r in runs.values() if 'direct' not in r['exp']]
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    cnt = defaultdict(lambda: defaultdict(list))  # (task,arm)->kind->list per run
    for r in E1:
        if r['model']!=model or r['source']!=src: continue
        c = defaultdict(int)
        for t in T[r['id']]: c[G[t['prim']]] += 1
        for k in order: cnt[(r['task'],r['arm'])][k].append(c[k])
        cnt[(r['task'],r['arm'])]['ALL'].append(len(T[r['id']]))
    tasks = sorted({k[0] for k in cnt})
    print(f'\n### {model} {src} ({len(tasks)} tasks) mean turns per run by kind; diff = paired per-task mean of (cand - other)')
    print('%-12s %6s %6s %6s %8s %8s  %s' % ('kind','cand','def','code','c-def','c-code','#tasks c>def'))
    for k in order+['ALL']:
        m = {a: st.mean(st.mean(cnt[(t,a)][k]) for t in tasks) for a in ('candidate','default','codemode')}
        dd = [st.mean(cnt[(t,'candidate')][k])-st.mean(cnt[(t,'default')][k]) for t in tasks]
        dc = [st.mean(cnt[(t,'candidate')][k])-st.mean(cnt[(t,'codemode')][k]) for t in tasks]
        print('%-12s %6.2f %6.2f %6.2f %+8.2f %+8.2f  %d/%d' % (k, m['candidate'], m['default'], m['codemode'], st.mean(dd), st.mean(dc), sum(x>0 for x in dd), sum(x<0 for x in dd)))
