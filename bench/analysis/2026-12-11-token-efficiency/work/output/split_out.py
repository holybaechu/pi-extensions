# Split each turn's exact output tokens into thinking / interim text / final text / call args, by fitted per-char ratios, scaled to the exact turn total.
import sqlite3,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
agg=collections.defaultdict(lambda: collections.Counter())
for rid,model,arm,src,cost,exp in db.execute("select id,model,arm,source,cost,exp from runs where exp not like '%direct'"):
    ts=db.execute("select idx,thinking_chars,text_chars,call_chars,n_calls,output,stop from turns where run=? order by idx",(rid,)).fetchall()
    k=(model,src,arm); a=agg[k]; a['runs']+=1; a['cost']+=cost
    last=len(ts)-1
    for idx,th,tx,cc,nc,o,stop in ts:
        e={'th':0.6*th,'tx':0.38*tx,'call':0.41*cc+65*nc}
        s=sum(e.values()) or 1
        for kk,v in e.items():
            tok=o*v/s
            if kk=='tx': kk='final' if nc==0 else 'interim'
            a[kk]+=tok
        a['out']+=o
for k in sorted(agg):
    a=agg[k];n=a['runs'];p=P[k[0]]
    print(*k,n,'cost/run %.3f out/run %d'%(a['cost']/n,a['out']/n),' '.join('%s %d tok $%.4f %.1f%%'%(x,a[x]/n,a[x]*p/n,100*a[x]*p/a['cost']) for x in ('th','interim','final','call')))
