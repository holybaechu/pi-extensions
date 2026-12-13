import sqlite3
exec(open('reg.py').read().split('for model in')[0])
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    rows=db.execute("""select t.thinking_chars,t.text_chars,t.call_chars,t.output,t.n_calls from turns t join runs r on r.id=t.run
     where r.model=? and r.arm=? and r.source in ('swe-rebench','shellbench') and r.exp not like '%direct'""",(model,arm)).fetchall()
    z=[r for r in rows if r[0]==0]
    A=[[tx,cc,nc,1] for th,tx,cc,o,nc in z];b=[r[3] for r in z]
    c=solve(A,b)
    pred=[sum(x*y for x,y in zip(a,c)) for a in A]
    ss=sum((p-y)**2 for p,y in zip(pred,b));st=sum((y-sum(b)/len(b))**2 for y in b)
    nz=[r for r in rows if r[0]>0]
    resid=sum(o-(c[0]*tx+c[1]*cc+c[2]*nc+c[3]) for th,tx,cc,o,nc in nz); thc=sum(r[0] for r in nz)
    print(model,arm,'noThink fit tx=%.3f call=%.3f percall=%.1f const=%.1f R2=%.3f'%(*c,1-ss/st),'| thinking tok/char=%.3f'%(resid/thc))
