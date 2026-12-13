import sqlite3,collections,re,json
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,status from runs where exp not like '%direct' and arm='candidate'")}
M=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: ([^\]\n]+)\]')
calls=collections.defaultdict(list)
for run,turn,idx,tool,cmd,res in c.execute("select run,turn,idx,tool,cmd,result from calls order by run,turn,idx"):
    if run in runs: calls[run].append((turn,idx,tool,cmd or '',res or ''))
cnt=collections.Counter();runs_with=collections.defaultdict(set);nxt=collections.Counter();ev=[]
for run,L in calls.items():
    m,a,s,st=runs[run]
    for j,(t,i,tool,cmd,res) in enumerate(L):
        mm=M.search(res)
        if not mm: continue
        cnt[(m,s)]+=1; runs_with[(m,s)].add(run)
        path=mm.group(2).strip()
        later=[x for x in L if x[0]>t]
        if not later: nxt[(m,s,'end')]+=1; ev.append((run,t,cmd[:100],'end'));continue
        t2=later[0][0]; nc=' '.join(x[3] for x in later if x[0]==t2)
        base=path.split('/')[-1]
        # files referenced in the cut cmd
        files=set(re.findall(r'[\w./-]+\.\w{1,5}\b',cmd))
        if base in nc or '/tmp/' in nc and 'shellmode' in nc: k='openlog'
        elif any(f in nc for f in files if '/' in f or len(f)>6): k='reread_same'
        else: k='other'
        nxt[(m,s,k)]+=1; ev.append((run,t,cmd[:120].replace('\n',' | '),k,nc[:120].replace('\n',' | ')))
print(cnt); print({k:len(v) for k,v in runs_with.items()})
for k in sorted(nxt): print(k,nxt[k])
json.dump(ev,open('capev.json','w'),indent=0)
