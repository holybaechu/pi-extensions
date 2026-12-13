import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
calls=collections.defaultdict(list)
for run,turn,cmd,res in c.execute("select c.run,c.turn,c.cmd,c.result from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,cmd or '',res or ''))
st=collections.defaultdict(collections.Counter)
for run,cl in calls.items():
    i,m,arm,task,status,cost,nt=R[run]
    first=[x for x in cl if re.search(r'\bfind\b',x[1])]
    if not first: st[(m,arm)]['nofind']+=1; continue
    f0=first[0]
    capped=bool(re.search(r'find[^;|&]*\|\s*(head|sed -n .?1,)',f0[1]))
    st[(m,arm)]['first_find_headN']+=capped
    if capped:
        later=' '.join(x[1] for x in cl if x[0]>f0[0] or x is not f0)
        rest=bool(re.search(r"tail -n \+\d+|sed -n '?\d{2,}|find [^|;]*(-type f)?[^|;]*(;|$|\| *(sort|grep|wc -l\b(?!)))",' '.join(x[1] for x in cl[cl.index(f0)+1:])))
        st[(m,arm)]['rest_listed']+=rest
        st[(m,arm)]['solved_if_capped']+=status=='solved'
        if not rest: st[(m,arm)]['notrest_solved']+=status=='solved'; st[(m,arm)]['notrest']+=1
    st[(m,arm)]['n']+=1
for k in sorted(st): print(k,dict(st[k]))
