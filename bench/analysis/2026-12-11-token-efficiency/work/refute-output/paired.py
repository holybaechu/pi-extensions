import sqlite3,collections,statistics as st,math
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
d=collections.defaultdict(list)
for m,arm,task,src,o,c,co,cr,cw in db.execute("select model,arm,task,source,t_output,cost,c_output,c_read,c_write from runs where exp not like '%direct' and source!='automationbench'"):
  d[(m,arm,task,src)].append((o,c,co,cr+cw))
for m in ('opus','sonnet'):
 for base in ('default','codemode'):
  for src in ('swe-rebench','shellbench','all'):
    lr=[];up=0;n=0;dt=[];dc=[];din=[]
    for (mm,arm,task,s),v in d.items():
      if mm!=m or arm!='candidate' or (src!='all' and s!=src): continue
      b=d[(m,base,task,s)]
      a=st.median(x[0] for x in v);bb=st.median(x[0] for x in b)
      lr.append(math.log(a/bb));up+=a>bb;n+=1
      dt.append(st.mean(x[0] for x in v)-st.mean(x[0] for x in b))
      dc.append(st.mean(x[1] for x in v)-st.mean(x[1] for x in b))
      din.append(st.mean(x[3] for x in v)-st.mean(x[3] for x in b))
    print(m,base,src,'out ratio %.3f'%math.exp(st.mean(lr)),'cand higher %d/%d'%(up,n),'mean dOut tok/run %+d'%st.mean(dt),'d$out %+.4f d$input(cache) %+.4f d$total %+.4f'%(st.mean(dt)*P[m],st.mean(din),st.mean(dc)))
