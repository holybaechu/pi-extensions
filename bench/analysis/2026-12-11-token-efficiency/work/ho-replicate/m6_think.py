# Item 6c: does thinking/text mention the stated limit or truncation?
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
from base import *
P={'10KB/256':re.compile(r'10\s?K|256 lines|10,?240',re.I),'50KB/2000':re.compile(r'50\s?K|2000 lines',re.I),'truncat/cut/omitted':re.compile(r'truncat|omitted|\bcut off\b|full output',re.I),'log file':re.compile(r'pi-bash|\.log\b',re.I)}
for w in ('cf','ho'):
    c=db(w)
    for m,s in CELLS:
        ids=[r[0] for r in cand_runs(c,w) if r[1]==m and r[2]==s]
        cnt=collections.Counter(); runs=collections.defaultdict(set)
        for run,th,tx in c.execute("select run,thinking,text from turns where run in (%s)"%','.join(map(str,ids))):
            t=(th or '')+' '+(tx or '')
            for k,p in P.items():
                if p.search(t): cnt[k]+=1; runs[k].add(run)
        print(w,m,s,'runs',len(ids),{k:(cnt[k],len(runs[k])) for k in P})
