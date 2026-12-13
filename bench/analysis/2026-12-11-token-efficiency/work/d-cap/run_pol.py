import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from replay import *
SETS={'low':dict(think=0.5,loose=False,t2=False),'mid':dict(think=0.75,loose=False,t2=True),'high':dict(think=1.0,loose=True,t2=True)}
res={}
for name,p in POL.items():
    row={k:summarize(replay(p,**kw),name) for k,kw in SETS.items()}
    res[name]=row
    cells=' | '.join(f"{g}: {row['low'][g]:+.2f}/{row['mid'][g]:+.2f}/{row['high'][g]:+.2f}" for g in row['low'])
    print(f"{name:40} {cells}")
json.dump(res,open('policies.json','w'),indent=1)
for name in ('50K (no cap)','class: reads 30K, others 10K','20K bytes-only'):
    for k in ('low','high'):
        pt=pertask(replay(POL[name],**SETS[k]))
        print(name,k,' '.join(f"{a[:2]}:{b[:10]}={v:+.1f}" for (a,b),v in sorted(pt.items(),key=lambda x:x[1])))
