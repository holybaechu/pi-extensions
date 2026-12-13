import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
for src in ['shellbench','swe-rebench']:
  R={r[0]:r for r in runs(c,src)}
  cost=collections.Counter(); A=collections.Counter()
  for r in R.values(): cost[(r[1],r[2])]+=r[5]
  last={}
  for run,idx in c.execute("select t.run,max(t.idx) from turns t join runs r on r.id=t.run where r.source=? group by t.run",(src,)): last[run]=idx
  for run,idx,out,co,thc,txc,nc in c.execute("select t.run,t.idx,t.output,t.c_output,t.thinking_chars,t.text_chars,t.n_calls from turns t join runs r on r.id=t.run where r.source=?",(src,)):
    if run not in R or idx!=last[run] or nc: continue
    m,arm=R[run][1],R[run][2]
    share=(txc or 0)/max((txc or 0)+(thc or 0),1)
    # tokens of text: approx out*share
    A[(m,arm,'txt$')]+=co*share; A[(m,arm,'txtch')]+=txc or 0; A[(m,arm,'n')]+=1
    # what if text were 300 chars
    A[(m,arm,'save$')]+=co*share*max(0,(txc or 0)-300)/max(txc or 1,1)
  for k in sorted(cost):
    print(src,k,'final text $/run %.4f = %.1f%%, chars/run %.0f; capped at 300 chars saves %.1f%%'%(A[k+('txt$',)]/36,100*A[k+('txt$',)]/cost[k],A[k+('txtch',)]/36,100*A[k+('save$',)]/cost[k]))
