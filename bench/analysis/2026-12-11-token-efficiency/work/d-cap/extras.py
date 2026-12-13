"""B: structured cut (headers kept, omitted sections named with log line ranges) - bound from overlap + command size of refetches.
C: binary guard - binary bytes printed in any candidate output.  D: long-line events (few lines omitted)."""
import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from replay import *
SETS={'low':dict(think=0.5,loose=False,t2=False),'mid':dict(think=0.75,loose=False,t2=True),'high':dict(think=1.0,loose=True,t2=True)}
# B
for mode in ('strict','loose'):
    D=collections.defaultdict(float)
    for e in ev:
        m,s=e['model'],e['source']; N=NT[e['run']]
        for f in e['fol']:
            if f['kind'] in ('refetch','log') or (mode=='loose' and f['kind']=='other'):
                D[e['run']]+=tokcost(m,s,f['rep'],f['turn'],N)+max(0,(f['arg']-90))/2.5*PR[m]['o']
    print('B structured-cut bound',mode,summarize(D,''))
# D: long-line events: uncut only events with <=5 omitted lines
for k,kw in SETS.items():
    print('D long-line (uncut events with <=5 omitted lines)',k,summarize(replay(lambda e:None if e['omitted']<=5 else 'same',**kw),''))
# C: binary
BINL=re.compile(r'[\x00-\x08\x0e-\x1f\x7f-\x9f\ufffd]')
PDFOBJ=re.compile(r'^\s*(\d+ 0 obj|endobj|stream|endstream|xref|trailer|startxref|%%EOF|<<.*>>|/[A-Z]\w+ )')
D=collections.defaultdict(float); ex=[]
for run,m,s,turn,cmd,res in c.execute("select r.id,r.model,r.source,k.turn,k.cmd,k.result from calls k join runs r on r.id=k.run where r.arm='candidate' and r.source!='automationbench' and r.exp not like '%direct'"):
    if not res: continue
    bad=0
    for l in res.split('\n'):
        if len(l)>0 and (len(BINL.findall(l))>0.1*len(l) or PDFOBJ.match(l)): bad+=len(l)+1
    if bad>300:
        D[run]+=tokcost(m,s,bad,turn,NT[run]); ex.append((run,turn,bad,len(res),cmd[:100]))
print('C binary bytes cost',summarize(D,''))
for x in sorted(ex,key=lambda x:-x[2])[:12]: print('  ',x)
