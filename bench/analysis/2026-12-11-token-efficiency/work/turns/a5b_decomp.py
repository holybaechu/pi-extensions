import sqlite3, statistics as st
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=c.execute("select model,source,task,arm,cost,c_output,c_write,c_read,c_input+c_warm,turns,result_chars,t_output,thinking_chars from runs where exp not like '%direct' and source!='automationbench'").fetchall()
from collections import defaultdict
g=defaultdict(list)
for r in rows: g[(r[0],r[1],r[2],r[3])].append(r[4:])
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    tasks=sorted({k[2] for k in g if k[0]==model and k[1]==src})
    for other in ('default','codemode'):
        d=[0]*9
        for t in tasks:
            a=[st.mean(x[i] for x in g[(model,src,t,'candidate')]) for i in range(9)]
            b=[st.mean(x[i] for x in g[(model,src,t,other)]) for i in range(9)]
            for i in range(9): d[i]+=(a[i]-b[i])/len(tasks)
        candcost=st.mean(st.mean(x[0] for x in g[(model,src,t,'candidate')]) for t in tasks)
        print(f'{model} {src:11} cand-{other:8}: d$ {d[0]:+.4f} ({100*d[0]/candcost:+.1f}%) = out {d[1]:+.4f} write {d[2]:+.4f} read {d[3]:+.4f} other {d[4]:+.4f} | dturns {d[5]:+.2f} dresult_ch {d[6]:+.0f} dout_tok {d[7]:+.0f} dthink_ch {d[8]:+.0f}')
