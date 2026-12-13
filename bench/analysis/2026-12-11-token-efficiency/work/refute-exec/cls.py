import sqlite3,re,json
from collections import defaultdict
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
RUNNER=re.compile(r"\b(mvnw?|gradlew?|cargo\s+(?:\+\S+\s+)?(?:test|nextest|build|check|clippy|run)|go\s+(?:test|build|vet)|pytest|unittest|npm\s+(?:run\s+)?(?:test|build|lint|typecheck)|pnpm\s+(?:run\s+|exec\s+)?(?:test|build|lint|vitest|jest|tsc|typecheck)|yarn\s+(?:test|build)|npx\s+(?:vitest|jest|tsc|eslint)|vitest|jest|tsc\b|make\b|tox)\b")
def text(tool,cmd,args):
    if tool=='bash': return cmd or ''
    if tool=='codemode': return cmd or args or ''
    return ''
def strip_heredoc(s): return re.sub(r"<<-?\s*['\"]?(\w+)['\"]?.*?\n\1\b","<<H",s,flags=re.S)
def load(src='swe-rebench'):
    runs={r[0]:r for r in c.execute("select id,model,arm,task,status,cost,turns from runs where exp like 'confirm-%-stock-pi' and source=?",(src,))}
    nturn={}
    for run,n in c.execute("select run,max(idx) from turns group by run"): nturn[run]=n
    out=[]
    for run,turn,idx,tool,cmd,args,res,rc,ms,ex in c.execute("select run,turn,idx,tool,cmd,args_json,result,result_chars,tool_ms,exit_code from calls"):
        if run not in runs: continue
        s=strip_heredoc(text(tool,cmd,args))
        m=RUNNER.search(s)
        out.append(dict(run=run,turn=turn,tool=tool,s=s,res=res or '',rc=rc or 0,ms=ms or 0,ex=ex,tb=bool(m),m=m.group(1) if m else None))
    return runs,nturn,out
def rcost(model,rc,turn,last,cpt=2.4):
    o,w,r=P[model]; later=last-turn  # turns after this one
    return rc/cpt*(w+r*max(later-1,0))/1e6
