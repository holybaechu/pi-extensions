# Frame per call (output tokens minus value chars / slope) by tool and argument form, single-call no-thinking no-text turns.
import sqlite3,json,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=db.execute("""select r.model,r.arm,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run
 join calls c on c.run=t.run and c.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0""").fetchall()
SLOPE=2.07
by=collections.defaultdict(list)
for m,arm,out,tool,a in rows:
    j=json.loads(a)
    form=','.join(f"{k}:{'null' if v is None else type(v).__name__}" for k,v in sorted(j.items()))
    def vals(x):
        if isinstance(x,str): return len(x)
        if isinstance(x,dict): return sum(vals(v) for v in x.values())
        if isinstance(x,list): return sum(vals(v) for v in x)
        if x is None: return 0
        return len(str(x))
    L=vals(j)
    if L>3000: continue
    by[(m,tool,form)].append(out-L/SLOPE)
for k,v in sorted(by.items()):
    if len(v)>=5: print('%-7s %-9s %-45s n=%4d median frame %.1f  p25 %.1f'%(k[0],k[1],k[2],len(v),st.median(v),sorted(v)[len(v)//4]))
