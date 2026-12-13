# Within task x model (Shellmode arm, E1+E2 = 6 runs): what separates cheaper from dearer runs. Component $ per run by phase label.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c,"source='automationbench' and arm='candidate'")
keys=['read','write','disc','guess-loop','help','local','final','prefix']
for model in ['opus','sonnet']:
    print('=====',model)
    spread=collections.Counter(); tot_spread=0
    for task in sorted(set(r['task'] for r in R)):
        rs=sorted([r for r in R if r['model']==model and r['task']==task],key=lambda r:r['cost'])
        rows=[]
        for r in rs:
            T,C=percall(r); p=PR[model]; d=collections.Counter()
            for x in C:
                k=plabel(x,'candidate'); k='help' if k.startswith('help') else k; k='read' if k=='read+write' else k
                d[k]+=x['ocost']+x['rcost']+x['reqcost']
            d['final']=T[-1]['output']*p['o']/1e6
            rows.append((r,d))
        lo=rows[:3]; hi=rows[3:]
        diff={k:(sum(d[k] for _,d in hi)-sum(d[k] for _,d in lo))/3 for k in keys}
        dc=(sum(r['cost'] for r,_ in hi)-sum(r['cost'] for r,_ in lo))/3
        for k in keys: spread[k]+=diff[k]
        tot_spread+=dc
        print('%-16s costs %s solved %s | dear3-cheap3 $%.4f: '%(task,' '.join('%.3f'%r['cost'] for r,_ in rows),''.join('S' if r['status']=='solved' else '.' for r,_ in rows),dc)+' '.join('%s %+.4f'%(k,v) for k,v in diff.items() if abs(v)>0.0015)+' | turns '+' '.join(str(r['turns']) for r,_ in rows))
    print('sum of dear-cheap gaps $%.3f: '%tot_spread+' '.join('%s %.0f%%'%(k,100*v/tot_spread) for k,v in spread.items()))
