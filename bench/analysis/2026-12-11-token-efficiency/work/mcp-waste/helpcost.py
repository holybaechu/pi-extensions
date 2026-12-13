import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from dup import *
def help_chars(res):
    L=res.split('\n'); n=0; i=0
    while i<len(L):
        if L[i].startswith('Usage: shellmode'):
            j=i+1; n+=len(L[i])+1+ (len(L[i-1])+2 if i>0 else 0)
            while j<len(L) and (L[j].startswith('  ') or L[j].startswith('Flags') or L[j]==''): n+=len(L[j])+1; j+=1
            i=j
        else: i+=1
    return n
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    tot=sum(r['cost'] for r in R if r['model']==model); nr=sum(1 for r in R if r['model']==model)
    hc=0;hcost=0;ocost=0;runs_with=0;nh=0; listc=0; lists=0; listcost=0; listturn=0; listalone=0
    for r in R:
        if r['model']!=model: continue
        T,C=percall(r); had=False
        for x in C:
            n=len(re.findall(r'--help',x['cmd'] or ''))
            if n:
                had=True; nh+=n
                h=help_chars(x['result'] or ''); hc+=h
                if x['result_chars']: hcost+=x['rcost']*h/x['result_chars']
                # output share: proportion of help invocations among invocations in call
                ninv=max(1,len(re.findall(r'shellmode\s',x['cmd'] or '')))
                ocost+=x['ocost']*n/ninv
        runs_with+=had
    print(model,'help invocations',nh,'in runs',runs_with,'/',nr,' help result $%.3f=%.2f%%  output share $%.3f=%.2f%%'%(hcost,100*hcost/tot,ocost,100*ocost/tot))
