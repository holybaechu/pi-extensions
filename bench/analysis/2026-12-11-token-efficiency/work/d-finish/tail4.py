import sqlite3, re, sys
sys.path.insert(0,'.')
from base import classify, primary, DB
from risk import FAILC
c=sqlite3.connect(DB,uri=True)
src=sys.argv[1]; model=sys.argv[2]; K=int(sys.argv[3]) if len(sys.argv)>3 else 5
for rid,task,st in c.execute("select id,task,status from runs where arm='candidate' and exp not like '%direct' and source=? and model=? order by task,rep",(src,model)).fetchall():
    ts=c.execute("select idx,coalesce(text,''),coalesce(thinking,'') from turns where run=? and n_calls>0 order by idx",(rid,)).fetchall()
    print('==',rid,task[:24],st,'toolturns',len(ts))
    for idx,tx,th in ts[-K:]:
        for cmd,res,err in c.execute("select cmd,result,is_error from calls where run=? and turn=?",(rid,idx)):
            f=[m.group(0) for m in FAILC.finditer(res or '')][:2]
            print(f"  t{idx} [{primary(classify(cmd))}{' ERR' if err else ''}{' FAILTXT'+str(f) if f else ''}] txt:{tx[:90]!r} | th:{th[:110]!r} | cmd:{(cmd or '')[:110]!r}")
