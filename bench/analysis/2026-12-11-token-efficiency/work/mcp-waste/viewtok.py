# Token chooser estimate: per-format chars/token (compact 1.98, raw JSON 2.15, measured on single-call turns) applied to the view port over direct-arm raw MCP results
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from view import *
from lib import *
c=con()
for cv,cj in [(1.98,2.15),(1.98,2.10),(1.98,2.20)]:
    vt=0; best=0; jt=0
    for x in c.execute("select result from calls where run in (select id from runs where arm='direct') and tool like 'mcp__%'"):
        r=x['result']; v=render(r if r.endswith('\n') else r+'\n')
        j=len(r)/cj
        if v is None: vt+=j; best+=j; jt+=j; continue
        t=len(v)/cv; vt+=t; best+=min(t,j); jt+=j
    print('cv %.2f cj %.2f: view-by-chars tokens %.0f, json-only %.0f (view saves %.1f%%), token-chooser saves further %.2f%% of MCP result tokens'%(cv,cj,vt,jt,100*(1-vt/jt),100*(vt-best)/vt))
