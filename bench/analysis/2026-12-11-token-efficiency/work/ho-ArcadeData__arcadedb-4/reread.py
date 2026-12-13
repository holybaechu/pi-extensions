import sqlite3,re
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
PR={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT=2.6
# (run, cut turn, reread turns)
cases=[(59,9,[16]),(59,17,[19]),(130,12,[13,14]),(204,12,[13]),(346,16,[22,23]),(420,21,[22,23])]
for rid,ct,rts in cases:
    model=db.execute("select model from runs where id=?",(rid,)).fetchone()[0]
    po,pw,pr=PR[model]
    nT=db.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
    res=db.execute("select result,result_chars from calls where run=? and turn=? order by result_chars desc",(rid,ct)).fetchone()
    m=re.search(r'\.\.\. (\d+) lines omitted',res[0]); om=int(m.group(1)) if m else 0
    lines=[l for l in res[0].splitlines() if 'omitted' not in l]
    avg=sum(len(l)+1 for l in lines)/len(lines)
    omc=om*avg
    save=omc/CPT*(pw+pr*(nT-1-ct))/1e6
    cost=0; det=[]
    for t in rts:
        o,cr,cw=db.execute("select output,cache_read,cache_write from turns where run=? and idx=?",(rid,t)).fetchone()
        rc=sum(r[0] for r in db.execute("select result_chars from calls where run=? and turn=?",(rid,t)))
        rem=nT-1-t
        c=o*po/1e6 + (rc/CPT+o)*(pw+pr*rem)/1e6 + cr*pr/1e6
        cost+=c; det.append((t,o,rc,round(c,4)))
    print(f"{rid} {model} cut@t{ct} omitted {om} lines ~{omc:.0f} chars, saved ${save:.4f}; reread {det} cost ${cost:.4f}; net ${cost-save:+.4f}")
