import sqlite3, sys, collections, json, re
try: sys.stdout.reconfigure(encoding='utf-8',errors='replace')
except Exception: pass
HO='file:D:/Projects/epsilon/.audit/edge3/heldout.db?mode=ro'
CF='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6,i=4e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6,i=2e-6)}
CONFIRM_EXPS=('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi')
def db(which='ho'): return sqlite3.connect(HO if which=='ho' else CF,uri=True)
def cand_runs(c,which='ho',arm='candidate',srcs=('swe-rebench','shellbench','automationbench')):
    q="select id,model,source,task,cost,status,turns from runs where arm=? and source in (%s)"%','.join('?'*len(srcs))
    args=[arm,*srcs]
    if which=='cf':
        q+=" and exp in (?,?)"; args+=list(CONFIRM_EXPS)
    return c.execute(q,args).fetchall()
CELLS=[('opus','swe-rebench'),('opus','shellbench'),('sonnet','swe-rebench'),('sonnet','shellbench')]
