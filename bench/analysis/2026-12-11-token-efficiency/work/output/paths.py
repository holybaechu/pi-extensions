# Repeated path characters in command lines (outside heredoc bodies): paths (>=12 chars, containing '/') already written earlier in the same run.
import sqlite3,re,collections,json,sys
sys.path.insert(0,'.')
from args import HD, db, P
PATH=re.compile(r"(?<![\w/.-])(?:\.{0,2}/)?[\w.@+-]+(?:/[\w.@+*-]+)+/?")
agg=collections.defaultdict(collections.Counter);costs=collections.Counter();runs=collections.Counter()
for rid,model,arm,src,cost in db.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench'"):
    k=(model,src,arm);runs[k]+=1;costs[k]+=cost
    seen=set();dirs=set()
    for tool,aj,cmd in db.execute("select tool,args_json,cmd from calls where run=? order by turn,idx",(rid,)):
        if tool not in ('bash','codemode','read','edit','write'): continue
        a=json.loads(aj)
        s=a.get('command') or a.get('code') or a.get('path') or ''
        s=HD.sub('',s)
        for p in PATH.findall(s):
            if len(p)<12: continue
            agg[k]['pathchars']+=len(p)
            if p in seen: agg[k]['repeat']+=len(p)
            else:
                d=p.rsplit('/',1)[0]
                if d in dirs and len(d)>8: agg[k]['dirrepeat']+=len(d)
            seen.add(p); dirs.add(p.rsplit('/',1)[0])
for k in sorted(agg):
    a=agg[k];n=runs[k];m=P[k[0]]*0.41*1.35
    print(*k,'path chars/run %d, exact repeat %d (%.2f%%), dir-prefix repeat on new paths %d (%.2f%%)'%(a['pathchars']/n,a['repeat']/n,100*a['repeat']*m/costs[k],a['dirrepeat']/n,100*a['dirrepeat']*m/costs[k]))
