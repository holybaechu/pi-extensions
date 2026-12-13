import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def callcost(run,turn,idx=None,include_out=True,chars=None):
    model,nt,cost=db.execute("select model,turns,cost from runs where id=?",(run,)).fetchone()
    po,pw,pr=P[model]
    q="select sum(result_chars) from calls where run=? and turn=?"+(" and idx=?" if idx is not None else "")
    rc=db.execute(q,(run,turn)+((idx,) if idx is not None else ())).fetchone()[0] if chars is None else chars
    tok=rc/2.4
    reads=max(nt-turn-2,0)
    c=tok*(pw+pr*reads)/1e6
    o=0
    if include_out:
        out,=db.execute("select output from turns where run=? and idx=?",(run,turn)).fetchone()
        o=out*po/1e6
        # turn overhead: cache read of whole context for that turn
    cr,=db.execute("select cache_read from turns where run=? and idx=?",(run,turn)).fetchone()
    return rc,c,o,cr*pr/1e6,cost
import sys
print('T0 superseded listing (result only):')
for run,model,arm in db.execute("select id,model,arm from runs where task like '446234%' and exp not like '%direct' order by model,arm,rep").fetchall():
    rc,c,o,crt,cost=callcost(run,0,include_out=False)
    print('  ',run,model,arm,rc,'$%.4f %.1f%%'%(c,100*c/cost))
for label,run,turn,idx,inc in [('455 refetch T3',455,3,None,True),('34 pdf diff T6 result',34,6,0,False),('203 T6 pdf diff',203,6,0,True),('204 T3 pdf part',204,3,0,False),
   ('118 T8 tail audit',118,8,0,True),('118 T12 verify',118,12,0,True),('35 T9 verify',35,9,0,True),('204 T8 verify',204,8,0,True),('454 T6 patch',454,6,0,True),('288 T4 pdf rerun',288,4,0,True),('120 T6 grep -L',120,6,0,False),('34 T5 capped',34,5,0,False),('120 T5 capped',120,5,0,False)]:
    rc,c,o,crt,cost=callcost(run,turn,idx,inc)
    print(label,'chars',rc,'result$%.4f out$%.4f turnCR$%.4f total$%.4f (%.1f%% of run)'%(c,o,crt,c+o+(crt if inc else 0),100*(c+o+(crt if inc else 0))/cost))
