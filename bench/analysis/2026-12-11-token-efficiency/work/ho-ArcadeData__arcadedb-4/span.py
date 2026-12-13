import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
PR={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT=2.6
def span(rid,ts):
    model=db.execute("select model from runs where id=?",(rid,)).fetchone()[0]
    po,pw,pr=PR[model]
    nT=db.execute("select count(*) from turns where run=?",(rid,)).fetchone()[0]
    tot=0
    for t in ts:
        o,cr=db.execute("select output,cache_read from turns where run=? and idx=?",(rid,t)).fetchone()
        rc=sum(r[0] for r in db.execute("select result_chars from calls where run=? and turn=?",(rid,t)))
        rem=nT-1-t
        tot+=o*po/1e6+(rc/CPT+o)*(pw+pr*rem)/1e6+cr*pr/1e6
    return tot
cases={
 'opus env probes (system mvn broken)':[(59,[10,11,12,13]),(130,[6,7,8]),(204,[9,10]),(60,[10,11,12]),(131,[7]),(202,[10,11,12]),(58,[10,12,13,14]),(132,[11,12]),(203,[])],
 'sonnet 346 sed-ate-file t9-13':[(346,[9,10,11,12,13])],
 'sonnet 346 DIAG t17-21 (PageManager flush thread, DBG)':[(346,[14,15,17,18,19,20,21])],
 'sonnet 420 PageManager wrong fix + DIAG t15-20':[(420,[15,16,17,18,19,20])],
 'opus 204 own-test compile fix t22-23':[(204,[22,23])],
 'opus 204 compaction-off experiment t14-16':[(204,[14,15,16])],
 'opus 130 hung suite t25-26':[(130,[25,26])],
}
for name,lst in cases.items():
    print(name, [(r,round(span(r,ts),4)) for r,ts in lst if ts])
