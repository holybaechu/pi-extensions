# Item 3a: argument keys and timeout values on Shellmode bash calls, both databases
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
for w in ('cf','ho'):
    c=db(w)
    for m,s in CELLS+[('opus','automationbench'),('sonnet','automationbench')]:
        ids=[r[0] for r in cand_runs(c,w) if r[1]==m and r[2]==s]
        keys=collections.Counter(); tv=collections.Counter(); n=0; first=collections.Counter()
        for (a,) in c.execute("select args_json from calls where run in (%s) and tool='bash'"%','.join(map(str,ids))):
            d=json.loads(a); n+=1
            keys[tuple(d.keys())]+=1
            if 'timeout' in d: tv['null' if d['timeout'] is None else 'num']+=1
            first[a[:12]]+=1
        print(w,m,s,'calls',n,dict(keys),dict(tv),first.most_common(3))
