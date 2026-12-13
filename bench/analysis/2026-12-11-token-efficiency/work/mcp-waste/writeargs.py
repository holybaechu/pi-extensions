# Write-call arguments: output cost, repeated text inside/between write commands (what a table-driven bulk call could remove), write turns per run
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model); p=PR[model]
    argc=0; rep=0; outcost=0; wturns=collections.Counter(); func=0; nwc=0
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r); seen=collections.Counter(); k=0
        for x in C:
            if plabel(x,'candidate') not in('write','read+write'): continue
            nwc+=1; k+=1; cmd=x['cmd'] or ''; argc+=len(cmd); outcost+=x['ocost']
            if re.search(r'\w+\(\)\s*\{',cmd): func+=1
            # repeated phrases (>=40 chars windows by sentence) within and across write calls in run
            for s in re.split(r'(?<=[.!?\n])\s+',cmd):
                s=s.strip()
                if len(s)>=40:
                    if seen[s]: rep+=len(s)
                    seen[s]+=1
        wturns[k]+=1
    # output tokens chars->cost: share of ocost by chars
    print(model,'write calls',nwc,'write arg chars/run %.0f'%(argc/48),'write output+ctx cost %.1f%%'%(100*outcost/tot),'repeated >=40-char sentences %.1f%% of write arg chars -> ~%.2f%% of cost'%(100*rep/argc,100*rep/argc*outcost/tot),'calls defining shell functions %d'%func,'write calls per run dist',sorted(wturns.items()))
