# Timeline replay of prompt-cache touches per run, all exps/arms.
# For each request n>=1: last touch = max(start of request n-1, last warm before start n).
# miss = cache_read_n < 0.5*(cache_read+cache_write of n-1) (and prefix > 2000 tok).
# Rule W0: extension handler returns "warm" whenever Pi asks during streaming phase and missCost>warmCost.
# Simulated warms at start_{n-1}+270s, then every 270s (+warm latency ignored) until start_n.
import sqlite3, json, datetime, sys
from collections import defaultdict
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
c=sqlite3.connect(DB,uri=True)
P={'opus':dict(w=5,r=0.2,o=20,i=4),'sonnet':dict(w=2.5,r=0.1,o=10,i=2)}
def iso(s): return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
TTL=300; DELAY=270
runs=c.execute("select id,exp,model,arm,source,task,cost,session,status,n_warm,c_warm from runs").fetchall()
agg=defaultdict(lambda: defaultdict(float))
events=[]
for rid,exp,model,arm,src,task,cost,sess,status,nw,cw in runs:
    e2='E2' if exp.endswith('direct') else 'E1'
    key=(model,e2,src,arm)
    a=agg[key]; a['runs']+=1; a['cost']+=cost
    if not sess: continue
    reqs=[]; warms=[]
    for raw in open(sess,encoding='utf-8'):
        e=json.loads(raw)
        if e.get('type')=='usage':
            u=e['usage']; warms.append((iso(e['timestamp']), u.get('cacheRead',0), u['cost']['total'])); continue
        m=e.get('message') or {}
        if m.get('role')=='assistant':
            u=m.get('usage') or {}
            reqs.append(dict(start=m['timestamp']/1000, end=iso(e['timestamp']), inp=u.get('input',0), cr=u.get('cacheRead',0), cw=u.get('cacheWrite',0), stop=m.get('stopReason')))
    pr=P[model]
    for n in range(1,len(reqs)):
        p,q=reqs[n-1],reqs[n]
        prefix=p['cr']+p['cw']+p['inp']
        lastw=[w for w in warms if p['start']<w[0]<q['start']]
        touch=max([p['start']]+[w[0] for w in lastw])
        gap=q['start']-p['start']; gap_touch=q['start']-touch
        miss = prefix>2000 and q['cr']<0.5*(p['cr']+p['cw'])
        misscost=(p['cr']+p['cw']-q['cr'])*(pr['w']-pr['r'])/1e6 if miss else 0
        # simulated rule W0: warms at p.start+270k, k=1.. while < q.start (only if Pi did not warm)
        if gap>DELAY:
            k=int((gap-1e-9)//DELAY)  # number of warm slots before next request
            simw=k*(prefix*pr['r']+pr['o']*1+2*pr['i'])/1e6
            pi_warmed=len(lastw)>0
            events.append((model,e2,src,arm,rid,task,n,round(gap),round(gap_touch),prefix,miss,round(misscost,4),len(lastw),round(sum(w[2] for w in lastw),4),k,round(simw,4),status))
            if not pi_warmed:
                a['w0_warms']+=k; a['w0_cost']+=simw; a['w0_saved']+=misscost
        if miss:
            a['miss']+=1; a['misscost']+=misscost
            if gap<=DELAY: a['miss_short']+=1
    a['pi_warms']+=len(warms); a['pi_warmcost']+=sum(w[2] for w in warms)
print('key runs cost | misses misscost$ %  | pi warms $ % | W0 extra warms $ saved$ net%')
for k in sorted(agg):
    a=agg[k]
    print(k,int(a['runs']),round(a['cost'],2),'|',int(a['miss']),round(a['misscost'],4),round(100*a['misscost']/a['cost'],2),'short',int(a['miss_short']),'|',int(a['pi_warms']),round(a['pi_warmcost'],4),round(100*a['pi_warmcost']/a['cost'],2),'|',int(a['w0_warms']),round(a['w0_cost'],4),round(a['w0_saved'],4),round(100*(a['w0_saved']-a['w0_cost'])/a['cost'],2))
print('\nevents gap>270s: model e2 src arm run task turn gap gap_since_touch prefix miss misscost piwarms piwarm$ simwarms simwarm$ status')
for ev in events: print(ev)
