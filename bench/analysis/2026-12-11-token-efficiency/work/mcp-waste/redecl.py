# Cost of the mid-session bash redeclaration (tool_addition after MCP server connects) in Shellmode MCP runs.
# Extra tokens measured as turn-1 cache-write minus turn-0 output minus list result tokens at the chars/token of other results.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c,"source='automationbench' and arm='candidate'")
for model in ['opus','sonnet']:
    p=PR[model]; tot=0; sv=0; ex=[]
    for r in R:
        if r['model']!=model: continue
        T=turns(c,r['id']); C=calls(c,r['id']); n=len(T); tot+=r['cost']
        rc=sum(x['result_chars'] for x in C if x['turn']==0)
        extra=T[1]['cache_write']+T[1]['input']-T[0]['output']-rc/2.08
        ex.append(extra)
        sv+=max(0,extra)*(p['w']+p['r']*max(0,n-2))/1e6
    ex.sort()
    print(model,'extra tok median %.0f p10 %.0f p90 %.0f'%(ex[len(ex)//2],ex[len(ex)//10],ex[9*len(ex)//10]),'cost $%.3f = %.2f%% of Shellmode AB cost ($%.4f/run)'%(sv,100*sv/tot,sv/len(ex)))
