# Share of the stub saving (all bodies >= X) that sits in the final (tool-free) request alone, and per-task concentration.
import sqlite3,re,sys,collections
exec(open('D:/Projects/epsilon/.audit/edge3/work/d-stub/replay.py').read().split("runs=c.execute")[0])
TPC=0.41
for X in (1000,2000):
  runs=c.execute("select id,model,source,cost,status,task from runs where arm='candidate' and source in ('swe-rebench','shellbench') and exp not like '%direct'").fetchall()
  agg=collections.defaultdict(lambda: collections.defaultdict(float)); per=collections.defaultdict(list)
  for rid,m,s,rc,st,task in runs:
    p=PR[m]; T=c.execute("select max(idx) from turns where run=?",(rid,)).fetchone()[0]
    lastcalls=c.execute("select n_calls from turns where run=? and idx=?",(rid,T)).fetchone()[0]
    g=fin=0
    for t,i,cmd in c.execute("select turn,idx,cmd from calls where run=?",(rid,)).fetchall():
      for k,b in bodies(cmd or ''):
        if len(b)<X: continue
        tok=esc_len(b)*TPC-STUB_TOK; nl=T-t
        if nl<=0 or tok<=0: continue
        g+=tok*(p['cw']+p['cr']*(nl-1))
        fin+=tok*(p['cw'] if t==T-1 else p['cr'])
    A=agg[(m,s)]; A['g']+=g; A['fin']+=fin; A['cost']+=rc; A['final_toolfree']+= (lastcalls==0)
    per[(m,s)].append((g,task[:18],st))
  print('X>=',X)
  for k,A in sorted(agg.items()):
    v=sorted(per[k],reverse=True); top=sum(x[0] for x in v[:6])
    bytask=collections.Counter()
    for g,tk,st in v: bytask[tk]+=g
    print(f" {k} gross {100*A['g']/A['cost']:.2f}% final-request-only {100*A['fin']/A['cost']:.2f}% toolfree-final {int(A['final_toolfree'])} top6runs share {top/A['g']:.2f} top tasks {[(t,round(100*x/A['g'])) for t,x in bytask.most_common(3)]}")
