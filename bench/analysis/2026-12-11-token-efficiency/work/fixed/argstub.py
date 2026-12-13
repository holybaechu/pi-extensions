# context (write-back + later reads) cost of large file-writing call arguments; how often the model later reads/edits the same file
import sqlite3, re, collections, json
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=.2),'sonnet':dict(o=10,w=2.5,r=.1)}
HD=re.compile(r"(?:cat|tee)\s*(?:-a\s*)?(?:>{1,2}\s*)?['\"]?([\w./~-]+\.\w+)['\"]?\s*<<-?\s*['\"]?(\w+)|<<-?\s*['\"]?(\w+)['\"]?\s*>{1,2}\s*['\"]?([\w./~-]+)")
PYW=re.compile(r"python3?\s+-\s*<<|python3?\s+<<")
TPC=0.39
out=collections.defaultdict(collections.Counter); samples=[]
for rid,model,arm,src,cost in db.execute("select id,model,arm,source,cost from runs where exp like '%stock-pi' and source!='automationbench'").fetchall():
    pr=P[model]; n=db.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
    calls=db.execute("select turn,idx,tool,cmd,arg_chars,args_json from calls where run=? order by turn,idx",(rid,)).fetchall()
    k=(model,src,arm); o=out[k]; o['cost']+=cost; o['runs']+=1
    for j,(t,i,tool,cmd,ac,aj) in enumerate(calls):
        R=max(0,n-1-(t+1))
        ctx=ac*TPC*(pr['w']+pr['r']*R)/1e6 if t+1<n else 0
        o['args_ctx']+=ctx
        path=None; kind=None
        if tool=='write': kind='write-tool'; path=json.loads(aj).get('path')
        elif tool=='edit': kind='edit-tool'; path=json.loads(aj).get('path')
        else:
            m=HD.search(cmd or '')
            if m: kind='heredoc'; path=m.group(1) or m.group(4)
            elif PYW.search(cmd or ''): kind='python-heredoc'
        if kind and ac>=1500:
            o['big_'+kind+'_ctx']+=ctx; o['big_'+kind+'_n']+=1
            if path:
                base=path.split('/')[-1]
                later=[c for c in calls[j+1:] if c[3] and base in c[3]]
                if later: o['big_'+kind+'_later_ref']+=1
                if kind=='heredoc' and len(samples)<6 and later: samples.append((rid,t,path,[l[3][:80] for l in later[:2]]))
for k in sorted(out):
    o=out[k]; C=o['cost']
    s=' '.join('%s n=%d ctx=%.1f%% laterref=%d'%(kd,o['big_'+kd+'_n'],100*o['big_'+kd+'_ctx']/C,o['big_'+kd+'_later_ref']) for kd in ('heredoc','python-heredoc','write-tool','edit-tool') if o['big_'+kd+'_n'])
    print(k,o['runs'],'all args ctx %.1f%% |'%(100*o['args_ctx']/C),s)
for s in samples: print(s)
