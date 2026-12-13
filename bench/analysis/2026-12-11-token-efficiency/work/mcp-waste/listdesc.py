# Counterfactual: tool list in the shell description (no --list turn). Saving = list turn's output (+ctx) + its request read; list tokens move to prefix (same read count when list was turn 0).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model); p=PR[model]
    sv=0; extra=0; ntok=[]; turn0=0; think=0; nlist=0; listturns=collections.Counter()
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r); n=len(T)
        for x in C:
            if label(x)!='list': continue
            nlist+=1; listturns[x['turn']]+=1
            ntok.append(x['rtok'])
            sv+=x['ocost']+x['reqcost']
            # prefix holds list from request 0: extra reads = (x['turn']+1) requests that previously lacked it
            extra+=x['rtok']*p['r']*(x['turn']+1)/1e6 + x['rtok']*(p['w']-p['w'])/1e6
            think+=T[x['turn']]['thinking_chars']
    ntok.sort()
    print(model,'list calls',nlist,'at turns',dict(listturns),'list tokens median %d'%ntok[len(ntok)//2],'gross saving $%.3f=%.2f%%'%(sv,100*sv/tot),'extra prefix reads $%.3f=%.2f%%'%(extra,100*extra/tot),'net %.2f%%'%(100*(sv-extra)/tot),'thinking chars/list turn %.0f'%(think/nlist))
