# Extra cache breakpoint after Pi's task-independent system sections (preamble, tools, rules, docs).
# A run gains STABLE*(Pw-Pr) when the tools-only prefix hit (read0==567) shows a recent identical prefix existed.
import sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
c=con()
STABLE=1254-567  # tokens: SB system (same sections + 5-token cwd) cached beyond the tool block
STABLE-=6
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','automationbench'):
    rs=[r for r in runs(c,sources=(src,)) if r[1]==model]
    tot=sum(r[5] for r in rs); save=0; hits=0
    for r in rs:
        rd0,cw0=c.execute("select cache_read,cache_write from turns where run=? and idx=0",(r[0],)).fetchone()
        if rd0==567:
            hits+=1; save+=STABLE*(P[model]['w']-P[model]['r'])/1e6
    print(model,src,'runs',len(rs),'tools-only hits',hits,'saving %.2f%%  $%.5f/run'%(100*save/tot,save/len(rs)), 'expected if every run hit %.2f%%'%(100*STABLE*(P[model]['w']-P[model]['r'])/1e6*len(rs)/tot) if src=='swe-rebench' else '')
