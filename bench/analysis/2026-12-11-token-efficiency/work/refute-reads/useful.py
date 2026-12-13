import sqlite3,collections,re,sys
sys.path.insert(0,'.')
from mycls import classify
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in c.execute("select id,model,arm from runs where exp not like '%direct' and source='swe-rebench'")}
TOK=re.compile(r'[A-Za-z_][A-Za-z0-9_]{5,}')
calls=collections.defaultdict(list); outs=collections.defaultdict(list)
for run,turn,tool,cmd,args,res in c.execute("select run,turn,tool,cmd,args_json,result from calls order by run,turn,idx"):
    if run in runs: calls[run].append((turn,tool,cmd or '',args or '',res or ''))
for run,idx,th,tx in c.execute("select run,idx,thinking,text from turns"):
    if run in runs: outs[run].append((idx,(th or '')+' '+(tx or '')))
agg=collections.defaultdict(lambda:[0,0,0])
for run,L in calls.items():
    m,a=runs[run]
    # token -> number of result lines containing it
    cnt=collections.Counter()
    for t,tool,cmd,args,res in L:
        for l in res.split('\n'):
            for w in set(TOK.findall(l)): cnt[w]+=1
    # later uses: tokens in args/thinking/text at turn > t (args of same turn excluded since they produced result)
    use=collections.defaultdict(set) # token -> set of turns used
    for t,tool,cmd,args,res in L:
        for w in TOK.findall(cmd+' '+args): use[w].add(t)
    for t,txt in outs[run]:
        for w in TOK.findall(txt): use[w].add(t)
    for t,tool,cmd,args,res in L:
        if classify(tool,cmd,args)!='view': continue
        lines=res.split('\n'); used=[False]*len(lines)
        for i,l in enumerate(lines):
            for w in set(TOK.findall(l)):
                if cnt[w]<=3 and any(u>t for u in use.get(w,())): used[i]=True;break
        near=[False]*len(lines)
        for i,u in enumerate(used):
            if u:
                for j in range(max(0,i-5),min(len(lines),i+6)): near[j]=True
        for i,l in enumerate(lines):
            agg[(m,a)][0]+=len(l)+1
            if not near[i]: agg[(m,a)][1]+=len(l)+1
for k in sorted(agg): print(k,'view chars',agg[k][0],'far share %.0f%%'%(100*agg[k][1]/agg[k][0]))
