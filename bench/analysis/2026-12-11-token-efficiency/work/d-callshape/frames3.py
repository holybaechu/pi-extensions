# Low quantiles of output tokens for very short single-call turns (value chars <= 60), no thinking/text: the floor of the frame.
import sqlite3,json,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
rows=db.execute("""select r.model,t.output,c.tool,c.args_json from turns t join runs r on r.id=t.run
 join calls c on c.run=t.run and c.turn=t.idx where t.n_calls=1 and t.thinking_chars=0 and t.text_chars=0""").fetchall()
by=collections.defaultdict(list)
for m,out,tool,a in rows:
    j=json.loads(a)
    body=j.get('command') if tool=='bash' else j.get('code') if tool=='codemode' else None
    if body is None: continue
    if len(body)>80: continue
    t=j.get('timeout','-')
    by[(m,tool,'null' if t is None else 'num' if isinstance(t,(int,float)) else str(t))].append((out,body,t))
for k,v in sorted(by.items()):
    v.sort()
    print(k,len(v),[o for o,_,_ in v][:12])
    for o,b,t in v[:4]: print('    ',o,repr(b)[:90],t)
