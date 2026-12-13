import sqlite3,re,json,collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20,w=5,r=0.2,i=4),'sonnet':dict(o=10,w=2.5,r=0.1,i=2)}
def con():
    c=sqlite3.connect(DB,uri=True); c.row_factory=sqlite3.Row; return c
def runs(c,where="source='automationbench'"):
    c.row_factory=sqlite3.Row
    return [dict(r) for r in c.execute(f"select * from runs where {where} order by id")]
def turns(c,run):
    return [dict(r) for r in c.execute("select * from turns where run=? order by idx",(run,))]
def calls(c,run):
    return [dict(r) for r in c.execute("select * from calls where run=? order by turn,idx",(run,))]
def attrib(c,run,model):
    """Per-call result token estimate and cost. result tokens of turn t measured as
    cw[t+1]+in[t+1]-out[t]; split across calls by result chars. Cost = write once + read on each later request."""
    p=PR[model]; T=turns(c,run); C=calls(c,run)
    byturn=collections.defaultdict(list)
    for x in C: byturn[x['turn']].append(x)
    n=len(T)
    for t in range(n):
        cs=byturn.get(t,[])
        if not cs: continue
        if t+1<n:
            rt=max(0,T[t+1]['cache_write']+T[t+1]['input']-T[t]['output'])
        else: rt=sum(x['result_chars'] for x in cs)/2.4
        later=max(0,n-t-2)
        tot=sum(x['result_chars'] for x in cs) or 1
        for x in cs:
            share=x['result_chars']/tot if tot else 1/len(cs)
            x['rtok']=rt*share
            x['rcost']=x['rtok']*(p['w']+p['r']*later)/1e6
            x['later']=later
            # arg output tokens: approximate by chars ratio of turn call_chars to output (not exact)
        # per-turn context read cost of the request following this turn
    return T,C
