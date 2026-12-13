# Independent replay: misses after long gaps, Pi warms, and rule W1 (warm while a tool call is in flight, streaming phase, missCost>warmCost).
import sqlite3, json, datetime
from collections import defaultdict
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2,20,4),'sonnet':(2.5,0.1,10,2)}
def t(s): return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
agg=defaultdict(lambda: defaultdict(float)); ev=[]
for rid,exp,model,arm,src,task,cost,sess,status in c.execute("select id,exp,model,arm,source,task,cost,session,status from runs"):
    E='E2' if exp.endswith('direct') else 'E1'; k=(model,E,src,arm); a=agg[k]; a['n']+=1; a['cost']+=cost
    w,r,o,i=P[model]
    T=c.execute("select idx,ts,model_ms,input,cache_read,cache_write from turns where run=? order by idx",(rid,)).fetchall()
    warms=[]
    if sess:
        for raw in open(sess,encoding='utf-8'):
            e=json.loads(raw)
            if e.get('type')=='usage': warms.append((t(e['timestamp']),e['usage']['cost']['total'],e['usage'].get('cacheRead',0)))
    a['piw']+=len(warms); a['piw$']+=sum(x[1] for x in warms)
    # tool time per turn
    tool=dict(c.execute("select turn,max(tool_ms) from calls where run=? group by turn",(rid,)).fetchall())
    for n in range(1,len(T)):
        p,q=T[n-1],T[n]
        ps=t(p[1])-(p[2] or 0)/1000; qs=t(q[1])-(q[2] or 0)/1000
        pref=p[3]+p[4]+p[5]; gap=qs-ps
        miss= pref>1500 and q[4]<0.5*(p[4]+p[5])
        mc=(p[4]+p[5]-q[4])*(w-r)/1e6 if miss else 0
        if miss: a['miss']+=1; a['miss$']+=mc
        if gap>270:
            pw=[x for x in warms if ps<x[0]<qs]
            nslots=int(gap//270)
            wc=nslots*(pref*r+o+2*i)/1e6
            pi_would= (pref*(w-r)-pref*r-o)/1e6>=0.05
            if not pw: a['w1warms']+=nslots; a['w1$']+=wc; a['w1save']+=mc
            ev.append((model,E,src,arm,rid,task[:28],n,round(gap),round((tool.get(p[0]) or 0)/1000),pref,miss,round(mc,4),len(pw),pi_would,nslots,round(wc,4),status))
for k in sorted(agg):
    a=agg[k]
    if a['miss'] or a['piw'] or a['w1warms']:
        print(k,int(a['n']),round(a['cost'],3),'miss',int(a['miss']),round(a['miss$'],4),'piw',int(a['piw']),round(a['piw$'],4),f"{100*a['piw$']/a['cost']:.2f}%",'W1 extra',int(a['w1warms']),round(a['w1$'],4),'save',round(a['w1save'],4),'net%',round(100*(a['w1save']-a['w1$'])/a['cost'],2))
print('gaps>270 by cell:',{k:sum(1 for e in ev if e[:4]==k) for k in sorted(set(e[:4] for e in ev))})
for e in ev: print(e)
