import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
# fit output tokens = a*arg_chars + b*ncalls on turns with no thinking/text
for model in ('opus','sonnet'):
  for arm in ('candidate','codemode','default'):
    rows=db.execute("""select t.output, t.call_chars, t.n_calls from turns t join runs r on r.id=t.run
      where r.task like 'ArcadeData%' and r.model=? and r.arm=? and t.thinking_chars=0 and t.text_chars=0 and t.n_calls>0""",(model,arm)).fetchall()
    # least squares 2 params
    sxx=sum(c*c for o,c,n in rows); sxn=sum(c*n for o,c,n in rows); snn=sum(n*n for o,c,n in rows)
    sxo=sum(c*o for o,c,n in rows); sno=sum(n*o for o,c,n in rows)
    det=sxx*snn-sxn*sxn
    a=(sxo*snn-sno*sxn)/det; b=(sxx*sno-sxn*sxo)/det
    print(model,arm,len(rows),'tok/char %.3f chars/tok %.2f frame %.1f'%(a,1/a,b))
