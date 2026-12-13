import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
from steps import step
c=conn()
R={r[0]:r for r in runs(c)}
cost=collections.Counter()
for r in R.values(): cost[(r[1],r[2])]+=r[5]
T={}
for run,idx,out,co,th,tx,thc,txc,cc,nc in c.execute("select t.run,t.idx,t.output,t.c_output,t.thinking,t.text,t.thinking_chars,t.text_chars,t.call_chars,t.n_calls from turns t join runs r on r.id=t.run where r.source='shellbench'"):
    T[(run,idx)]=(out,co,thc or 0,txc or 0,cc or 0,nc)
A=collections.Counter(); multi=collections.Counter(); wsizes=collections.defaultdict(list)
wr=collections.defaultdict(list)
for run,turn,tool,cmd,ac in c.execute("select c.run,c.turn,c.tool,c.cmd,c.arg_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn"):
    if step(tool,cmd or '')=='write': wr[run].append((turn,ac or 0))
for rid,r in R.items():
    m,arm=r[1],r[2]; key=(m,arm)
    w=wr.get(rid,[])
    A[key+('nwrite',)]+=len(w); A[key+('wchars',)]+=sum(x[1] for x in w)
    if len(w)>1: multi[key]+=1; A[key+('rewrite_chars',)]+=sum(x[1] for x in w[1:])
    # final turn
    last=max(i for (rr,i) in T if rr==rid)
    out,co,thc,txc,cc,nc=T[(rid,last)]
    A[key+('final$',)]+=co; A[key+('final_txt',)]+=txc
    # cost of rewrites: output $ of those turns
    for turn,ac in w[1:]:
        A[key+('rewrite$',)]+=T[(rid,turn)][1]
    for turn,ac in w[:1]:
        A[key+('write1$',)]+=T[(rid,turn)][1]
for k in sorted(cost):
    g=lambda x:A[k+(x,)]
    print(k,'writes/run %.2f chars/run %.0f runs>1write %d rewrite chars/run %.0f rewrite-turn out$ %.2f%% first-write-turn out$ %.1f%% final-turn out$ %.1f%% final text chars %.0f'%(g('nwrite')/36,g('wchars')/36,multi[k],g('rewrite_chars')/36,100*g('rewrite$')/cost[k],100*g('write1$')/cost[k],100*g('final$')/cost[k],g('final_txt')/36))
