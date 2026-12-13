# Do JSON escapes cost output tokens? Regress turn output on raw arg chars, escape chars, newline count for no-thinking turns.
import sqlite3,json
exec(open('reg.py').read().split('for model in')[0])
for model in ('opus','sonnet'):
  for arms in (('candidate','default'),('codemode',)):
    rows=[]
    for rid,idx,tx,o,nc in db.execute(f"""select t.run,t.idx,t.text_chars,t.output,t.n_calls from turns t join runs r on r.id=t.run where r.model=? and r.arm in ({','.join('?'*len(arms))}) and t.thinking_chars=0 and t.n_calls>0 and r.exp not like '%direct'""",(model,*arms)):
        raw=esc=nl=nonascii=0
        for (aj,) in db.execute("select args_json from calls where run=? and turn=?",(rid,idx)):
            a=json.loads(aj)
            for v in a.values():
                if isinstance(v,str):
                    raw+=len(v); nl+=v.count('\n'); esc+=v.count('"')+v.count(chr(92))+v.count('\t'); nonascii+=sum(1 for ch in v if ord(ch)>127)
        rows.append(([raw,nl,esc,nonascii,tx,nc,1],o))
    c=solve([r[0] for r in rows],[r[1] for r in rows])
    print(model,arms,len(rows),'raw=%.3f nl=%.3f esc=%.3f nonascii=%.3f text=%.3f percall=%.1f const=%.1f'%tuple(c))
