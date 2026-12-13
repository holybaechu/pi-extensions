# Item 7: cache misses (turn whose cache_read is far below the previous prefix) and the tool time before them; warming
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
for w in ('cf','ho'):
    c=db(w)
    for arm in ('candidate','default','codemode'):
      for m,s in CELLS:
        rs=[r for r in cand_runs(c,w,arm) if r[1]==m and r[2]==s]
        nturn=0; miss=[]; C=sum(r[4] for r in rs)
        warm=c.execute("select sum(n_warm),sum(c_warm),sum(n_warm>0) from runs where id in (%s)"%','.join(str(r[0]) for r in rs)).fetchone()
        long300=0; long_runs=set(); fired=0
        for r in rs:
            T=c.execute("select idx,cache_read,cache_write,input,cost,model_ms from turns where run=? order by idx",(r[0],)).fetchall()
            ms=collections.defaultdict(int)
            for turn,tm,res in c.execute("select turn,tool_ms,result from calls where run=?",(r[0],)):
                ms[turn]=max(ms[turn],tm or 0)
                if (tm or 0)>300000: long300+=1; long_runs.add(r[0])
                if res and re.search(r'timed out after|Command timed out',res): fired+=1
            for a,b in zip(T,T[1:]):
                nturn+=1
                prev=a[1]+a[2]
                if b[1] < prev-2000:
                    p=PR[m]; lost=(prev-b[1])*(p['w']-p['r'])
                    miss.append((r[0],b[0],a[1]+a[2],b[1],ms[a[0]]//1000,round(lost,4)))
        lost=sum(x[5] for x in miss)
        print(w,arm,m,s,'runs %d turns %d misses %d (lost $%.4f = %.2f%% of cell) calls>300s %d in %d runs; timeouts fired %d; warm calls %s runs %s $%.4f (%.2f%% of cell)'%(len(rs),nturn,len(miss),lost,100*lost/C,long300,len(long_runs),fired,warm[0],warm[2],warm[1] or 0,100*(warm[1] or 0)/C))
        if arm=='candidate':
            for x in miss: print('     miss run %d turn %d prefix %d read %d prev-tool %ds lost $%.4f'%x)
