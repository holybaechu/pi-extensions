import sqlite3,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in c.execute("select id,model,source,arm,turns,cost,n_warm from runs where exp like 'confirm-%-stock-pi'")}
A=collections.defaultdict(lambda:[0,0,0,0])
for run,turn,rc in c.execute("select run,turn,result_chars from calls"):
    if run not in runs: continue
    m,s,a,N,cost,nw=runs[run]
    k=(m,s,a)
    A[k][0]+=rc; A[k][1]+=rc*max(0,N-turn-2); A[k][2]+=rc*(turn<N-1)
for k in sorted(A):
    t,rr,w,_=A[k]; print(k,'R=%.2f written frac %.3f'%(rr/max(w,1),w/max(t,1)))
