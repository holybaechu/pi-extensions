# Item 8: first request: turn-0 cache read/write, system sections, docs section size
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
for w in ('cf','ho'):
    c=db(w)
    for arm in ('candidate','default','codemode'):
      for m,s in CELLS+[('opus','automationbench'),('sonnet','automationbench')]:
        rs=[r for r in cand_runs(c,w,arm) if r[1]==m and r[2]==s]
        if not rs: continue
        cr=collections.Counter(); secs=collections.Counter(); pc=0; tot0=[]
        for r in rs:
            t0=c.execute("select input,cache_read,cache_write from turns where run=? and idx=0",(r[0],)).fetchone()
            cr[t0[1]]+=1; tot0.append(t0[0]+t0[1]+t0[2])
            for sec,L in c.execute("select section,length(text) from system where run=? and seq=0",(r[0],)): secs[sec]+=1
            pcx=c.execute("select length(text) from system where run=? and section='project_context'",(r[0],)).fetchone()
            if pcx: pc+=1
        docs=c.execute("select distinct length(text) from system where section='docs' and run in (%s)"%','.join(str(r[0]) for r in rs)).fetchall()
        print(w,arm,m,s,'n=%d turn0 cache_read dist'%len(rs),dict(cr.most_common(6)),'turn0 tokens median %d'%sorted(tot0)[len(tot0)//2],'project_context runs %d'%pc,'docs chars',docs)
