# Frame per call vs number of parameters emitted, for non-bash, non-codemode tools (direct MCP + Pi read/write/edit), single-call no-thinking no-text turns.
import sqlite3,json,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=db.execute("""select r.model,r.arm,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run
 join calls c on c.run=t.run and c.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0""").fetchall()
def vals(x):
    if isinstance(x,str): return len(x)
    if isinstance(x,dict): return sum(vals(v)+0 for v in x.values())
    if isinstance(x,list): return sum(vals(v) for v in x)
    if x is None: return 0
    return len(str(x))
def nkeys(x):
    if isinstance(x,dict): return len(x)+sum(nkeys(v) for v in x.values())
    if isinstance(x,list): return sum(nkeys(v) for v in x)
    return 0
pts=collections.defaultdict(list)
for m,arm,out,tool,a in rows:
    j=json.loads(a)
    L=vals(j)
    if L>3000: continue
    fam='bash' if tool=='bash' else 'codemode' if tool=='codemode' else 'other'
    nn=sum(1 for v in j.values() if v is None)
    pts[(m,fam,nkeys(j),nn)].append(out-L/2.07)
for k,v in sorted(pts.items()):
    if len(v)>=3: print('%-7s %-9s keys=%d nulls=%d n=%4d median %.1f'%(k+(len(v),st.median(v))))
