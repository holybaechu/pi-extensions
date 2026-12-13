import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
import statistics as st, math
c=conn()
R=runs(c)
cuts=collections.Counter()
for run, in c.execute("select c.run from calls c join runs r on r.id=c.run where r.source='shellbench' and r.arm='candidate' and c.result like '%lines omitted. Full output%'"): cuts[run]+=1
D=collections.defaultdict(list)
for i,m,arm,task,s,cost,nt in R: D[(m,task,arm)].append((cost,nt,cuts[i]))
for m in ['opus','sonnet']:
    xs=[];ys=[]
    for task in sorted(set(t for (mm,t,a) in D if mm==m)):
        cand=D[(m,task,'candidate')]; de=D[(m,task,'default')]; cm=D[(m,task,'codemode')]
        r=st.median(x[0] for x in cand)/st.median(x[0] for x in de)
        ncut=sum(x[2] for x in cand)/3
        xs.append(ncut); ys.append(math.log(r))
        print(m,task[:28],'R_def %.2f R_cm %.2f cuts/run %.1f turns %.1f/%.1f/%.1f'%(r,st.median(x[0] for x in cand)/st.median(x[0] for x in cm),ncut,sum(x[1] for x in cand)/3,sum(x[1] for x in de)/3,sum(x[1] for x in cm)/3))
    n=len(xs); mx=sum(xs)/n; my=sum(ys)/n
    cov=sum((a-mx)*(b-my) for a,b in zip(xs,ys)); vx=sum((a-mx)**2 for a in xs); vy=sum((b-my)**2 for b in ys)
    print(m,'corr(cuts/run, log R) = %.2f slope %.3f per cut'%(cov/math.sqrt(vx*vy),cov/vx))
    lo=[y for x,y in zip(xs,ys) if x<1]; hi=[y for x,y in zip(xs,ys) if x>=1]
    print(m,'geo R tasks <1 cut/run: %.3f (%d), >=1: %.3f (%d)'%(math.exp(sum(lo)/len(lo)),len(lo),math.exp(sum(hi)/len(hi)),len(hi)))
