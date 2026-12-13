# Per task: candidate cuts/run vs output-token delta (candidate - default, and - codemode), means over reps. Tests whether the 10KB cap drives extra output.
import sqlite3,collections,statistics as st
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
d=collections.defaultdict(list)
for rid,model,arm,task,src,out,nc,cost,rc in db.execute("select id,model,arm,task,source,t_output,n_calls,cost,result_chars from runs where exp not like '%direct' and source!='automationbench'"):
    cuts=db.execute("select sum(truncated) from calls where run=?",(rid,)).fetchone()[0] or 0
    d[(model,src,task,arm)].append((out,nc,cuts,cost,rc))
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    tasks=sorted({k[2] for k in d if k[0]==model and k[1]==src})
    grp=collections.defaultdict(lambda:[0,0,0,0,0,0])
    for t in tasks:
        c=d[(model,src,t,'candidate')];df=d[(model,src,t,'default')];cm=d[(model,src,t,'codemode')]
        cuts=st.mean(x[2] for x in c)
        g='cut' if cuts>=0.67 else 'nocut'
        G=grp[g];G[0]+=1
        G[1]+=st.mean(x[0] for x in c)-st.mean(x[0] for x in df)
        G[2]+=st.mean(x[0] for x in c)-st.mean(x[0] for x in cm)
        G[3]+=st.mean(x[1] for x in c)-st.mean(x[1] for x in df)
        G[4]+=st.mean(x[3] for x in c)-st.mean(x[3] for x in df)
        G[5]+=st.mean(x[4] for x in c)-st.mean(x[4] for x in df)
    for g,G in grp.items():
        n=G[0]; print(model,src,g,'tasks',n,'dOut vs def %+.0f tok/run ($%+.4f), vs code %+.0f, dCalls %+.1f, dCost %+.4f, dResultChars %+.0f'%(G[1]/n,G[1]/n*P[model],G[2]/n,G[3]/n,G[4]/n,G[5]/n))
