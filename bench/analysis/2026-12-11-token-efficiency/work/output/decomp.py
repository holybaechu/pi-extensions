# Exact per-turn output split: fixed per-call framing (65 tok/call), call args (0.41 tok/char JSON), text (0.38 tok/char; final = no-call turn), thinking = remainder. Output-price dollars only.
import sqlite3,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
agg=collections.defaultdict(collections.Counter)
for rid,model,arm,src,cost in db.execute("select id,model,arm,source,cost from runs where exp not like '%direct'"):
    g='coding' if src!='automationbench' else 'automation'
    for k in ((model,src,arm),(model,g,arm)):
        a=agg[k];a['runs']+=1;a['cost']+=cost
    for o,cc,nc,tx,thc in db.execute("select output,call_chars,n_calls,text_chars,thinking_chars from turns where run=?",(rid,)):
        e={'frame':65*nc,'args':0.41*cc,'final' if nc==0 else 'interim':0.38*tx}
        s=sum(e.values())
        if thc>0: e['think']=max(0,o-s)
        elif s>0:
            e={x:v*o/s for x,v in e.items()}
        else: e['think']=o
        if thc>0 and o<s: e={x:v*o/s for x,v in e.items()}
        for k in ((model,src,arm),(model,g,arm)):
            for x,v in e.items(): agg[k][x]+=v
            agg[k]['out']+=o
for k in sorted(agg):
    a=agg[k];n=a['runs'];p=P[k[0]];c=a['cost']
    print(*k,n,'$%.3f/run out %.1f%%:'%(c/n,100*a['out']*p/c),' '.join('%s %d tok %.1f%%'%(x,a[x]/n,100*a[x]*p/c) for x in ('think','args','frame','final','interim')))
