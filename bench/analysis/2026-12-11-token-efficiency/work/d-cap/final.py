"""Final sizing. low: eliminated follow-up turns save only cache read + call frames (thinking moves to the earlier turn),
strict refetch detection, first follow-up turn only. exp: half the turn's output saved, strict+hand-labelled refetches,
two follow-up turns. high: whole turn output saved, any non-write read in the next two turns counts as refetch."""
import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from replay import *
SETS={'low':dict(think=0.0,loose=False,t2=False),'exp':dict(think=0.5,loose=False,t2=True),'high':dict(think=1.0,loose=True,t2=True)}
POL2={
 'P1 code-read 20K': POL['code-read 20K, else 10K/256'],
 'P1b code-read 30K': POL['code-read 30K, else 10K/256'],
 'P2 all reads 20K (logs/builds 10K)': POL['class: reads 20K, others 10K'],
 'P2b all output 20K bytes-only': POL['20K bytes-only'],
 'P2c all 30K/768': POL['30K/768'],
 'P2d no cap (Pi 50K)': POL['50K (no cap)'],
 'P4 bytes-only 10K': POL['bytes-only 10K'],
 'P6 long-line (events with <=5 omitted lines uncut)': lambda e:None if e['omitted']<=5 else 'same',
}
out={}
for name,p in POL2.items():
    r={k:summarize(replay(p,**kw),name) for k,kw in SETS.items()}
    out[name]=r
    print(f"{name:52}"+' | '.join(f"{g} {r['low'][g]:+.2f}/{r['exp'][g]:+.2f}/{r['high'][g]:+.2f}" for g in r['low']))
json.dump(out,open('final.json','w'),indent=1)
