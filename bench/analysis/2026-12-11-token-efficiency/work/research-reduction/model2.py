# Per-run: tool-result cost = chars/2.4 * (write + read*(turns after)). Shares are of the run's own cost; averaged as ratio of sums.
import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
q="""select r.model,r.source,r.id,r.cost,r.turns,r.c_output,
 (select coalesce(sum(result_chars),0) from calls c where c.run=r.id),
 (select coalesce(sum(result_chars*(r.turns-c.turn-1)),0) from calls c where c.run=r.id)
 from runs r where r.arm='candidate' and r.exp like 'confirm-%-stock-pi'"""
agg={}
for m,s,i,cost,t,co,rc,rr in db.execute(q):
  o,w,rd=P[m]; a=agg.setdefault((m,s),[0,0,0,0,0])
  a[0]+=1;a[1]+=cost;a[2]+=rc/2.4*w/1e6;a[3]+=max(rr,0)/2.4*rd/1e6;a[4]+=co
for (m,s),(n,c,w,r,co) in sorted(agg.items()):
  print(f"{m:6} {s:15} n={n} $/run={c/n:.3f} result_write={w/c:.1%} result_read={r/c:.1%} result_total={(w+r)/c:.1%} output={co/c:.1%}")
