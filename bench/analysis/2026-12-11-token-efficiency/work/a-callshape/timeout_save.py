# Replay of dropping the bash timeout key. Candidate arm, E1. Saving per call = F*p_out + Fin*(p_w + p_r*later_turns)
# minus a `timeout N ` prefix (P tokens out + carry) on share q of calls.
import sqlite3,json,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
runs=c.execute("select id,model,source,cost,turns from runs where arm='candidate' and exp not like '%direct'").fetchall()
nt={r:n for r,n in c.execute("select run,count(*) from turns group by run")}
calls=collections.defaultdict(list)
for run,turn,a in c.execute("select run,turn,args_json from calls where tool='bash'"):
    calls[run].append((turn,json.loads(a)))
scen={'low':(15,5,4,0.45),'exp':(18,12,4,0.25),'high':(21,20,3,0.10)}
agg=collections.defaultdict(lambda: collections.defaultdict(float))
stats=collections.defaultdict(collections.Counter)
for run,model,src,cost,turns in runs:
    po,pw,pr=PR[model]; T=nt.get(run,turns)
    for name,(F,Fin,P,q) in scen.items():
        s=0
        for turn,d in calls[run]:
            later=max(T-turn-1,0)
            s+=F*po+Fin*(pw+pr*later)
            s-=q*(P*po+P*(pw+pr*later))
        agg[(model,src)][name]+=s
    agg[(model,src)]['cost']+=cost; agg[(model,src)]['n']+=1
    for turn,d in calls[run]:
        stats[(model,src)]['calls']+=1; stats[(model,src)]['null' if d.get('timeout') is None else 'num']+=1
for k in sorted(agg):
    a=agg[k]; print(k,'runs',int(a['n']),'calls/run %.1f'%(stats[k]['calls']/a['n']),dict(stats[k]),' saving %:',' / '.join('%.2f'%(100*a[n]/a['cost']) for n in ('low','exp','high')))
