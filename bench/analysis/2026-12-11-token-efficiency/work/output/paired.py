# Per-task paired output comparison: geo-mean over tasks of median(candidate)/median(baseline) for output tokens and components.
import sqlite3,collections,math,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
d=collections.defaultdict(list)
for rid,model,arm,task,src,tout,th,tx,nc,cost,stat in db.execute("select id,model,arm,task,source,t_output,thinking_chars,text_chars,n_calls,cost,status from runs where exp not like '%direct' and source!='automationbench'"):
    cc=db.execute("select coalesce(sum(call_chars),0) from turns where run=?",(rid,)).fetchone()[0]
    fin=db.execute("select coalesce(sum(text_chars),0) from turns where run=? and n_calls=0",(rid,)).fetchone()[0]
    d[(model,src,task,arm)].append(dict(out=tout,th=th,tx=tx,fin=fin,cc=cc,nc=nc,c_out=0,solved=stat=='solved'))
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    tasks=sorted({k[2] for k in d if k[0]==model and k[1]==src})
    for base in ('default','codemode'):
      line=[]
      for m in ('out','th','fin','cc','nc'):
        lr=[]
        for t in tasks:
          a=st.median(x[m] for x in d[(model,src,t,'candidate')]); b=st.median(x[m] for x in d[(model,src,t,base)])
          if a>0 and b>0: lr.append(math.log(a/b))
        line.append('%s %.3f'%(m,math.exp(sum(lr)/len(lr))))
      print(model,src,'cand/'+base,' '.join(line))
print('--- sign counts (tasks cand>base / total) and pooled run means')
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    tasks=sorted({k[2] for k in d if k[0]==model and k[1]==src})
    for base in ('default','codemode'):
      s=[];
      for m in ('out','cc','nc'):
        w=sum(1 for t in tasks if st.median(x[m] for x in d[(model,src,t,'candidate')])>st.median(x[m] for x in d[(model,src,t,base)]))
        s.append('%s %d/%d'%(m,w,len(tasks)))
      print(model,src,base,' '.join(s))
