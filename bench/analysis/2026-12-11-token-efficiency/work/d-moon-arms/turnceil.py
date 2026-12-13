# Ceiling of codemode's turn count at Shellmode's result volume: (turn gap) x (mean cache-read cost per turn + 100 output tokens).
import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    r={}
    for a in ('candidate','default','codemode'):
      r[a]=db.execute("select avg(cost),avg(turns),sum(c_read)/sum(turns) from runs where exp like 'confirm-%-stock-pi' and model=? and source=? and arm=?",(m,s,a)).fetchone()
    c=r['candidate']; per=c[2]+100*P[m]
    for b in ('default','codemode'):
      gap=c[1]-r[b][1]
      print(f"{m} {s[:3]} vs {b}: turn gap {gap:.1f}, per-turn {per:.4f}, ceiling {gap*per/c[0]*100:.1f}% of cand ${c[0]:.4f}")
