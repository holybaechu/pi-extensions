import sqlite3,statistics as st
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for model in ['opus','sonnet']:
  for src in ['shellbench','swe-rebench']:
    for arm in ['candidate','default','codemode']:
      runs=c.execute("select id,cost from runs where model=? and source=? and arm=? and exp not like '%direct'",(model,src,arm)).fetchall()
      tot=sum(r[1] for r in runs); n=len(runs)
      fo=ft=fth=fcost=0; ratios=[]; lastcalls=0
      for rid,cost in runs:
        ts=c.execute("select idx,n_calls,output,c_output,text_chars,thinking_chars,cost,stop from turns where run=? order by idx",(rid,)).fetchall()
        # trailing turns with no calls
        i=len(ts)-1
        while i>=0 and ts[i][1]==0:
          idx,nc,out,co,tc,thc,tcost,stop=ts[i]
          fo+=out; ft+=tc; fth+=thc; fcost+=co
          i-=1
      # text-only turns ratio
      print(model,src,arm,n,f"tot/run {tot/n:.4f} final c_out/run {fcost/n:.4f} ({fcost/tot*100:.1f}%) out tok/run {fo/n:.0f} text {ft/n:.0f} think {fth/n:.0f}")
# chars per token on text-only turns w/o thinking
for model in ['opus','sonnet']:
  r=c.execute("select sum(t.output),sum(t.text_chars),count(*) from turns t join runs r on r.id=t.run where r.model=? and t.thinking_chars=0 and t.n_calls=0 and t.text_chars>200",(model,)).fetchone()
  print(model,'text-only no-call turns chars/tok',r[1]/r[0],r[2])
  r=c.execute("select sum(t.output),sum(t.text_chars),sum(t.thinking_chars),count(*) from turns t join runs r on r.id=t.run where r.model=? and r.source='shellbench' and t.n_calls=0",(model,)).fetchone()
  print(model,'shellbench no-call turns out,text,think,n',r)
