import sqlite3,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
for m in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source!='automationbench'",(m,arm)).fetchall()
    th=0;res0=[];cost=0;fin=0;nthk=0;nt=0;args=0;frame=0
    for rid,c in runs:
      cost+=c
      for o,cc,nc,tx,thc in db.execute("select output,call_chars,n_calls,text_chars,thinking_chars from turns where run=?",(rid,)):
        nt+=1
        r=o-65*nc-0.41*cc-0.38*tx
        if thc>0: th+=max(r,0);nthk+=1
        else: res0.append(r)
        if nc==0: fin+=0.38*tx
        args+=0.41*cc;frame+=65*nc
    n=len(runs);p=P[m]
    res0.sort()
    print(m,arm,'think/run %d (%.1f%%) turns w/ thinking %d/%d; no-think residual median %.0f p90 %.0f; frame %.1f%% args %.1f%% final %.1f%%'%(th/n,100*th*p/cost,nthk,nt,st.median(res0),res0[int(.9*len(res0))],100*frame*p/cost,100*args*p/cost,100*fin*p/cost))
