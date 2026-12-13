import sqlite3,re,json,collections,sys
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20,w=5,r=0.2,i=4),'sonnet':dict(o=10,w=2.5,r=0.1,i=2)}
c=sqlite3.connect(DB,uri=True); c.row_factory=sqlite3.Row
def runs(where):
    return [dict(r) for r in c.execute(f"select * from runs where {where} order by id")]
def turns(run): return [dict(r) for r in c.execute("select * from turns where run=? order by idx",(run,))]
def calls(run): return [dict(r) for r in c.execute("select * from calls where run=? order by turn,idx",(run,))]
REDECL=520
CAND="source='automationbench' and arm='candidate'"
def attrib(r):
    """per call: rtok (measured result tokens of its turn split by chars), unit $ per result token (write + reads on later requests)."""
    p=PR[r['model']]; T=turns(r['id']); C=calls(r['id']); n=len(T)
    by=collections.defaultdict(list)
    for x in C: by[x['turn']].append(x)
    for t,cs in by.items():
        if t+1<n: rt=max(0,T[t+1]['cache_write']+T[t+1]['input']-T[t]['output']-(REDECL if (t==0 and r['arm']=='candidate' and r['source']=='automationbench') else 0))
        else: rt=sum(x['result_chars'] for x in cs)/2.0
        later=max(0,n-t-2)
        tot=sum(x['result_chars'] for x in cs) or 1
        for x in cs:
            x['rtok']=rt*x['result_chars']/tot
            x['tpc']=rt/tot
            x['unit']=(p['w']+p['r']*later)/1e6
            x['later']=later
            x['rcost']=x['rtok']*x['unit']
    return T,C
