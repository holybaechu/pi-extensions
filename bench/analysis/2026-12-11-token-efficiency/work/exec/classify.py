# classifier for build/test/run commands on coding tasks (edge3). Read-only on edge3.db.
import sqlite3,re,json,sys
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
c=sqlite3.connect(DB,uri=True)
PRICE={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
CPT={'swe-rebench':2.6,'shellbench':2.2,'automationbench':2.0}   # measured lower bounds of chars/token
HEREDOC=re.compile(r"<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n.*?\n\s*\1\s*(?=\n|$)",re.S)
STR=r"(`(?:[^`\x5c]|\x5c.)*`|\"(?:[^\"\x5c]|\x5c.)*\"|'(?:[^'\x5c]|\x5c.)*')"
def shell_text(tool,cmd,args):
    if tool=='codemode':
        out=[]
        for m in re.finditer(r"command\s*:\s*"+STR,cmd,re.S):
            out.append(m.group(1)[1:-1])
        for m in re.finditer(r"tools\.bash\(\s*"+STR,cmd,re.S):
            out.append(m.group(1)[1:-1])
        s='\n'.join(out)
    elif tool=='bash': s=cmd
    else: return ''
    return HEREDOC.sub('<<HEREDOC\n',s)
W=r"(?:^|[\n;&|(]\s*|\btimeout\s+\d+\w?\s+|\bxargs\s+|\benv\s+\S+=\S+\s+|\bsudo\s+)"
TEST=(r"(?:\./)?(?:mvnw?\b[^\n|;]*\b(?:test|verify)\b|(?:\./)?gradlew?\b[^\n|;]*\btest|cargo\s+(?:\+\S+\s+)?(?:test|nextest)\b"
      r"|go\s+test\b|(?:python3?\s+-m\s+)?pytest\b|uv\s+run\s+(?:python\s+-m\s+)?pytest"
      r"|(?:npx|pnpm|yarn)\s+(?:exec\s+)?(?:vitest|jest|mocha|playwright)|(?:npm|pnpm|yarn)\s+(?:run\s+)?test"
      r"|vitest\b|jest\b|make\s+test|tox\b|python3?\s+-m\s+unittest)")
BUILD=(r"(?:\./)?(?:mvnw?\b[^\n|;]*\b(?:compile|install|package|test-compile)\b|(?:\./)?gradlew?\b"
       r"|cargo\s+(?:build|check|clippy|fmt|run)\b|go\s+(?:build|vet|run)\b|(?:npx\s+)?tsc\b"
       r"|(?:npm|pnpm|yarn)\b[^\n|;]*\b(?:build|lint|typecheck|check|format)\b|(?:npx\s+|pnpm\s+exec\s+)?ox(?:lint|fmt)\b|mvnw?\s"
       r"|ruff\b|eslint\b|prettier\b|mypy\b|black\b|flake8\b|javac\b|make\b|gofmt\b|golangci-lint\b)")
INSTALL=(r"(?:pip3?\s+install|python3?\s+-m\s+pip\s+install|uv\s+(?:pip|sync|add)|(?:npm|pnpm|yarn)\s+(?:install|i|add|ci)\b"
         r"|apt(?:-get)?\s+install|go\s+(?:mod|get)\b|cargo\s+(?:fetch|install|update))")
RUN=(r"(?:python3?\s+(?:-c\b|-m\s+\w|[\w./-]+\.py)|node\s+(?:-e\b|[\w./-]+\.[cm]?js)|java\s+(?:-cp|-jar|[\w.]+)"
     r"|go\s+run|npx\s+tsx|deno\s+run|bun\s+run)")
PAT=[(k,re.compile(W+p,re.I)) for k,p in (('test',TEST),('build',BUILD),('install',INSTALL),('run',RUN))]
EDITPY=re.compile(r"python3?\s+-\s*<<",re.I)
def classify(sh):
    for k,p in PAT:
        if p.search(sh): return k
    return None
def filt(sh):
    f=[]
    if re.search(r"\|\s*tail\b",sh): f.append('tail')
    if re.search(r"\|\s*head\b",sh): f.append('head')
    if re.search(r"\|\s*(?:grep|egrep|rg)\b",sh): f.append('grep')
    if re.search(r">\s*/tmp/\S+\.(?:log|txt|out)|>\s*\S+\.log|\btee\b",sh): f.append('log')
    if re.search(r"(?:mvnw?|cargo|pytest|npm|pnpm|go\s+test)[^\n|]*\s-(?:q|-quiet|-silent)\b",sh): f.append('quiet')
    return f
def core(sh):
    # the first build/test segment with cd and filters stripped
    for line in re.split(r"\n|;|&&|\|\|",sh):
        if classify(line):
            s=re.split(r"\s*\|\s*|\s*2>&1|\s*>\s*\S+",line)[0]
            return re.sub(r"\s+"," ",s).strip()
    return ''
MOD=re.compile(r"sed\s+-i|cat\s*>|>\s*[\w./-]+\.(?:java|py|rs|go|ts|js|tsx|kt)\b|tee\s+[\w./]|python3?\s+-\s*<<|git\s+(?:checkout|stash|apply|reset)|\bpatch\b|perl\s+-[pi]|cargo\s+fmt|oxfmt|gofmt\s+-w",re.I)
def load(where="r.source!='automationbench' and r.exp not like '%direct'"):
    runs={r[0]:r for r in c.execute("select id,model,arm,task,source,status,cost,turns from runs r where "+where)}
    nt={}
    for run,idx,co,cr,cw,out,ms in c.execute("select run,idx,c_output,c_read,c_write,output,model_ms from turns"):
        if run in runs: nt.setdefault(run,{})[idx]=(co,cr,cw,out,ms or 0)
    calls=[]
    for run,turn,idx,tool,cmd,args,res,rc,ise,ms in c.execute("select run,turn,idx,tool,cmd,args_json,result,result_chars,is_error,tool_ms from calls order by run,turn,idx"):
        if run not in runs: continue
        cmd=cmd or ''
        sh=shell_text(tool,cmd,args)
        k=classify(sh) if sh else None
        calls.append(dict(run=run,turn=turn,idx=idx,tool=tool,cmd=cmd,sh=sh,res=res or '',rc=rc or 0,err=ise,ms=ms or 0,cls=k,
            filt=filt(sh) if k else [],core=core(sh) if k else '',
            mod=bool(tool in('edit','write') or MOD.search(sh or '') or re.search(r"tools\.(?:edit|write)",cmd))))
    return runs,nt,calls
def result_cost(run,turn,rc,model,source,nt):
    p=PRICE[model]; tok=rc/CPT[source]
    later=sum(1 for i in nt[run] if i>turn)
    return tok*(p['w']+p['r']*max(later-1,0))/1e6  # written once at turn+1, re-read in the turns after
def turn_cost(run,turn,nt):
    co,cr,cw,out,ms=nt[run][turn]; return co+cr
