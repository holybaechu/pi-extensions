# Inferred cost of tool-result tokens on short runs: write once + read on each later turn.
import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
q="""select r.model,r.source,count(distinct r.id),avg(r.cost),
 sum(c.result_chars*1.0)/count(distinct r.id),
 sum(c.result_chars*(r.turns-c.turn-1))*1.0/count(distinct r.id)
 from runs r join calls c on c.run=r.id where r.arm='candidate' and r.exp like 'confirm-%-stock-pi' group by r.model,r.source"""
for m,s,n,cost,rc,rc_reads in db.execute(q):
  o,w,rd=P[m]; tok=rc/2.4; reads=rc_reads/2.4
  cw=tok*w/1e6; cr=reads*rd/1e6
  print(f"{m:6} {s:15} n={n} $/run={cost:.3f} resTok={tok:.0f} write$={cw:.4f} read$={cr:.4f} share={(cw+cr)/cost:.1%} readPartOfResult={cr/(cw+cr):.1%}")
