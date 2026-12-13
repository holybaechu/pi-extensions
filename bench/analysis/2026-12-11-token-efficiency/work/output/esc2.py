# Compare fits: output vs raw-string chars vs JSON-escaped chars (no-thinking call turns). Better R2 = closer to what the model emits.
import sqlite3,json
exec(open('reg.py').read().split('for model in')[0])
def fit(rows):
    c=solve([r[0] for r in rows],[r[1] for r in rows]);b=[r[1] for r in rows];m=sum(b)/len(b)
    ss=sum((sum(x*y for x,y in zip(r[0],c))-r[1])**2 for r in rows);st=sum((y-m)**2 for y in b);return c,1-ss/st
for model in ('opus','sonnet'):
  for arms in (('candidate','default'),('codemode',)):
    R=[];J=[];E=[]
    for rid,idx,tx,o,nc in db.execute(f"""select t.run,t.idx,t.text_chars,t.output,t.n_calls from turns t join runs r on r.id=t.run where r.model=? and r.arm in ({','.join('?'*len(arms))}) and t.thinking_chars=0 and t.n_calls>0 and r.exp not like '%direct'""",(model,*arms)):
        raw=js=esc=0
        for (aj,) in db.execute("select args_json from calls where run=? and turn=?",(rid,idx)):
            a=json.loads(aj)
            for v in a.values():
                if isinstance(v,str): raw+=len(v); j=len(json.dumps(v,ensure_ascii=False))-2; js+=j; esc+=j-len(v)
        R.append(([raw,tx,nc],o));J.append(([js,tx,nc],o));E.append(([raw,esc,tx,nc],o))
    (cr,r2r),(cj,r2j),(ce,r2e)=fit(R),fit(J),fit(E)
    print(model,arms,len(R),'raw: %.3f/char R2 %.4f | json: %.3f/char R2 %.4f | raw+esc: raw %.3f esc %.3f R2 %.4f'%(cr[0],r2r,cj[0],r2j,ce[0],ce[1],r2e))
