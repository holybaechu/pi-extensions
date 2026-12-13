import pickle, statistics as st, re
from collections import defaultdict, Counter
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
G = {'nav':'nav','search':'srch','read':'read','read+search':'r+s','py':'conv','convert':'conv','git':'git',
     'edit':'edit','edit+test':'e+t','test':'test','install':'misc','fs':'misc','other':'misc','noop':'misc','textonly':'misc','final':'END','mcp':'misc'}
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    print(f'### {model} {src}')
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        pc=Counter(); tc=Counter()
        for r in rs:
            seq=[G[t['prim']] for t in T[r['id']]]
            for a,b in zip(seq,seq[1:]): pc[(a,b)]+=1
            for a,b,c in zip(seq,seq[1:],seq[2:]): tc[(a,b,c)]+=1
        n=len(rs)
        print(f'  {arm:9} pairs/run: '+'  '.join(f'{a}>{b} {v/n:.2f}' for (a,b),v in pc.most_common(10)))
        print(f'  {"":9} triples/run: '+'  '.join(f'{a}>{b}>{c} {v/n:.2f}' for (a,b,c),v in tc.most_common(6)))
