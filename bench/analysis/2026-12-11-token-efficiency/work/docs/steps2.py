import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
from steps import step
c=conn()
R={r[0]:r for r in runs(c)}
tc={}
for run,idx,cost,co,cr,cw,out in c.execute("select t.run,t.idx,t.cost,t.c_output,t.c_read,t.c_write,t.output from turns t join runs r on r.id=t.run where r.source='shellbench'"):
    tc[(run,idx)]=(cost,co,cr,cw)
A=collections.defaultdict(collections.Counter)
seen=set()
for run,turn,tool,cmd,res,rc,ac in c.execute("select c.run,c.turn,c.tool,c.cmd,c.result,c.result_chars,c.arg_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    i,m,arm,task,status,cost,nt=R[run]
    k=step(tool,cmd or '')
    if k not in ('caplog','write','verify'):
        L=(res or '').split('\n'); tot=sum(len(l)+1 for l in L) or 1
        lc=sum(len(l)+1 for l in L if line_class(l)=='list')
        k='listing' if lc/tot>0.6 else ('doc' if k=='doc' else 'read')
    key=(m,arm)
    A[key][k+'_n']+=1; A[key][k+'_ch']+=rc or 0
    w=char_cost(m,nt,turn); A[key][k+'_res$']+=(rc or 0)*w
    if (run,turn) not in seen:
        seen.add((run,turn))
        co,crd=tc[(run,turn)][1],tc[(run,turn)][2]
        A[key][k+'_turn_out$']+=co; A[key][k+'_turn_read$']+=crd; A[key][k+'_turns']+=1
for key in sorted(A):
    a=A[key]; print(key)
    for k in ['listing','read','doc','caplog','write','verify']:
        n=a[k+'_n']/36
        if not n: continue
        print('   %-8s calls/run %.2f turns/run %.2f  chars/call %6.0f  res$/run %.4f  issuing-turn out$/run %.4f read$/run %.4f'%(k,n,a[k+'_turns']/36,a[k+'_ch']/max(a[k+'_n'],1),a[k+'_res$']/36,a[k+'_turn_out$']/36,a[k+'_turn_read$']/36))
