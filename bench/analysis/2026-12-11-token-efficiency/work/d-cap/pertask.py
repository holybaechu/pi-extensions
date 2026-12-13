import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from common import *
import statistics as st
c=db()
cuts=json.load(open('cuts.json')); nc=collections.Counter(e['run'] for e in cuts)
R=collections.defaultdict(list)
for id,model,arm,source,task,status,cost,turns,rc in c.execute("select id,model,arm,source,task,status,cost,turns,result_chars from runs where source!='automationbench' and exp not like '%direct'"):
    R[(model,source,task,arm)].append((cost,turns,status=='solved',rc,nc.get(id,0),id))
for model in ('opus','sonnet'):
  print('==',model)
  for (m,s,t,a) in sorted(k for k in R if k[0]==model and k[3]=='candidate'):
    cand=R[(m,s,t,'candidate')]; d=R[(m,s,t,'default')]; cm=R[(m,s,t,'codemode')]
    md=lambda L: st.median(x[0] for x in L)
    print(f"{s[:3]} {t[:22]:22} cand ${md(cand):.3f} def ${md(d):.3f} cm ${md(cm):.3f} r/def {md(cand)/md(d):.2f} r/cm {md(cand)/md(cm):.2f} cuts {[x[4] for x in cand]} solved c{sum(x[2] for x in cand)} d{sum(x[2] for x in d)} m{sum(x[2] for x in cm)} turns c{st.median(x[1] for x in cand)} d{st.median(x[1] for x in d)} m{st.median(x[1] for x in cm)} rc c{st.median(x[3] for x in cand)//1000}k d{st.median(x[3] for x in d)//1000}k m{st.median(x[3] for x in cm)//1000}k ids{[x[5] for x in cand]}")
