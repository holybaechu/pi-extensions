import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
print(c.execute("select group_concat(section,' > ') from (select section from system where run=21 order by seq)").fetchone())
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
C={'candidate':1312,'default':2347,'codemode':2932}
S=collections.defaultdict(lambda:[0,0,0,0,0])
for run,m,a,s,cost,N in c.execute("select id,model,arm,source,cost,turns from runs where exp like 'confirm-%-stock-pi' and source!='automationbench'"):
    r0,w0,inp=c.execute("select cache_read,cache_write,input from turns where run=? and idx=0",(run,)).fetchone()
    nt=c.execute("select count(*) from turns where run=?",(run,)).fetchone()[0]
    w,r=P[m]; K=C[a]
    bench=(max(0,K-r0)*w+min(K,r0)*r+K*r*(nt-1))/1e6
    cold=(K*w+K*r*(nt-1))/1e6
    docs=325  # 1299 chars /4
    dbench=(docs*(w if r0<0.9*K else r) + docs*r*(nt-1))/1e6
    x=S[(m,s,a)]; x[0]+=1;x[1]+=cost;x[2]+=bench;x[3]+=cold;x[4]+=dbench
for k in sorted(S):
    n,cost,b,cd,d=S[k]; print(k,n,'const bench %.2f%% cold %.2f%% docs(325tok) bench %.2f%%'%(100*b/cost,100*cd/cost,100*d/cost))
