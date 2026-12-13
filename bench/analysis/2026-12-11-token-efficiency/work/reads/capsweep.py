"""Cap sweep from the Shellmode arm's own cut events. Per model+source measure: p = share of cuts followed by a re-fetch
(reread/opened log), F = follow-up turn overhead $ (turn cache read + command output), f = new chars fetched / omitted chars.
For cap X (bytes): outputs whose full size S (uncut: len; cut: shown+omitted est) exceeds X are cut: content saved (S-X),
with prob p a follow-up costing F + f*(S-X) chars. Compared with the real 10K cap (baseline = recomputed same way)."""
import sys,collections,json;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *
c=db(); NT=nturns(c)
ev=json.load(open('D:/Projects/epsilon/.audit/edge3/work/reads/cap_events.json'))
evk={(e['run'],e['turn']):e for e in ev}
nr=collections.Counter();tot=collections.defaultdict(float)
for run,model,arm,source,*_,cost,turns in runs(c,"r.arm='candidate' and r.exp not like '%direct'"): tot[(model,source)]+=cost;nr[(model,source)]+=1
# measure p,F,f
P=collections.defaultdict(lambda:[0,0,0.0,0.0,0.0])
for e in ev:
    g=(e['model'],e['source']); a=P[g]; a[0]+=1
    res=[r for r, in c.execute("select result from calls where run=? and turn=?",(e['run'],e['turn'])) if 'omitted. Full output' in (r or '')][0]
    om=e['omitted']*len(res)/max(res.count('\n')+1,1); e['om']=om
    a[4]+=om
    if e['action']!='moved_on':
        a[1]+=1
        t=e['turn']+1
        cr=c.execute("select c_read from turns where run=? and idx=?",(e['run'],t)).fetchone()[0]
        ac=c.execute("select sum(arg_chars) from calls where run=? and turn=?",(e['run'],t)).fetchone()[0] or 0
        a[2]+=cr+min(ac,600)/2.5*PR[e['model']]['o']; a[3]+=e['newch']+e['repch']
par={}
for g,a in P.items():
    p=a[1]/a[0]; F=a[2]/max(a[1],1); f=min(1.0,a[3]/max(a[4],1)*a[0]/max(a[1],1))
    par[g]=(p,F,f); print(g,'cuts',a[0],f"p={p:.2f} F=${F:.4f} f={f:.2f}")
sizes=collections.defaultdict(list)
for run,model,source,turn,res in c.execute("select r.id,r.model,r.source,c.turn,c.result from calls c join runs r on r.id=c.run where r.arm='candidate' and r.exp not like '%direct'"):
    e=evk.get((run,turn))
    S=len(res or '') + (e['om'] if e and 'omitted. Full output' in (res or '') else 0)
    sizes[(model,source)].append((S,turn,NT[run],run))
def cost(g,X):
    p,F,f=par.get(g,(0.5,0.005,0.5)); m=g[0]; tot_=0
    for S,t,N,run in sizes[g]:
        shown=min(S,X); w,r=tokcost(m,shown,t,N); tot_+=w+r
        if S>X:
            w2,r2=tokcost(m,f*(S-X),t+1,N); tot_+=p*(F+w2+r2)
    return tot_
for g in sorted(sizes):
    n=nr[g]; avg=tot[g]/n; base=cost(g,10240)
    print(g,' '.join(f"{X//1024}K:{100*(cost(g,X)-base)/n/avg:+.2f}%" for X in (4096,6144,8192,10240,16384,20480,32768,10**9)))
