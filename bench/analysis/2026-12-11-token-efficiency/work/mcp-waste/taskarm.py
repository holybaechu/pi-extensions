# Per task x arm: $/run and $ by phase (output+ctx+results), plus prefix and final turn
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c)
K=['disc','read','write','guess','local','prefix','final']
for model in ['opus','sonnet']:
    print('=====',model,'cols:',' '.join(K))
    for task in sorted(set(r['task'] for r in R if r['source']=='automationbench')):
        line=[]
        for arm in ['candidate','codemode','default','direct']:
            rs=[r for r in R if r['model']==model and r['task']==task and r['arm']==arm]
            d=collections.Counter(); p=PR[model]
            for r in rs:
                T,C=percall(r)
                for x in C:
                    k=plabel(x,arm); k='disc' if k.startswith('disc') or k.startswith('help') else k
                    k='read' if k in('read+write',) else k; k='guess' if k=='guess-loop' else k
                    d[k]+=x['ocost']+x['rcost']+x['reqcost']
                d['prefix']+=(T[0]['cache_write']+T[0]['cache_read']+T[0]['input'])*p['r']*len(T)/1e6
                d['final']+=T[-1]['output']*p['o']/1e6
            n=len(rs)
            line.append('%s %.3f[%s]'%(arm[:4],sum(r['cost'] for r in rs)/n,' '.join('%.0f'%(1000*d[k]/n) for k in K)))
        print('%-15s'%task,' | '.join(line))
