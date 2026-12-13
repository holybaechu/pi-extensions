import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from common import *
random.seed(0)
SOURCES=('swe-rebench','shellbench','automationbench')
def sd_rep(groups):
    """pooled within-task SD of log cost (ddof=1), and median max/min ratio"""
    vs=[];rr=[];cv=[]
    for xs in groups:
        if len(xs)<2: continue
        l=[math.log(x) for x in xs]; vs.append(statistics.variance(l)); rr.append(max(xs)/min(xs)); cv.append(statistics.stdev(xs)/statistics.fmean(xs))
    return math.sqrt(statistics.fmean(vs)), statistics.median(rr), statistics.fmean(cv), len(vs)
print('== 1a rep spread inside one experiment: pooled SD of log cost between reps (=~CV), median max/min of 3 reps, mean CV; n task-cells')
for m in ('opus','sonnet'):
    for s in SOURCES:
        conf=list(costs(CONF[m],'candidate',s).values())
        ho=[xs for e,a in HO_SLOTS[m] for xs in costs(e,a,s).values()]
        st_c=[xs for a in('default','codemode') for xs in costs(CONF[m],a,s).values()]
        st_h=[xs for a in('default','codemode') for xs in costs(HOCD[m],a,s).values()]
        f=lambda g: '%.3f / x%.2f / %.3f (n=%d)'%sd_rep(g)
        print(m,s,'| confirm Shellmode',f(conf),'| heldout Shellmode 7 slots',f(ho),'| confirm stock',f(st_c),'| heldout stock',f(st_h))
print()
print('== 1a per task, held-out Shellmode: within-slot rep SD of log (pooled over 7 slots) and between-slot SD of log median; expected SD of median-of-3 if slots were exchangeable; permutation p')
def between(m,s,B=4000):
    slots=[costs(e,a,s) for e,a in HO_SLOTS[m]]
    rows=[];tot_obs=0;tot_null=[0]*B
    rng=random.Random(5)
    for t in sorted(slots[0]):
        groups=[sl[t] for sl in slots]
        lm=[math.log(med(g)) for g in groups]
        obs=statistics.pvariance(lm)
        within=math.sqrt(statistics.fmean([statistics.variance([math.log(x) for x in g]) for g in groups]))
        pool=[x for g in groups for x in g]
        nulls=[]
        for b in range(B):
            rng.shuffle(pool)
            v=statistics.pvariance([math.log(med(pool[3*i:3*i+3])) for i in range(len(groups))])
            nulls.append(v); tot_null[b]+=v
        tot_obs+=obs
        p=sum(v>=obs for v in nulls)/B
        rows.append((t,within,math.sqrt(obs),math.sqrt(statistics.fmean(nulls)),p,min(med(g) for g in groups),med([med(g) for g in groups]),max(med(g) for g in groups)))
    ptot=sum(v>=tot_obs for v in tot_null)/B
    return rows,ptot
for m in ('opus','sonnet'):
    for s in SOURCES:
        rows,ptot=between(m,s)
        print(m,s,'all-task permutation p (between-slot variance of medians, summed) = %.4f'%ptot)
        for t,w,b,e,p,lo,md,hi in rows:
            print('   %-40s rep SD %.3f | between-slot SD of medians %.3f vs exchangeable %.3f | p %.3f | median $%.3f-%.3f-%.3f'%(t[:40],w,b,e,p,lo,md,hi))
        print('   mean: rep SD %.3f, between-slot SD %.3f, exchangeable %.3f'%(math.sqrt(statistics.fmean([r[1]**2 for r in rows])),math.sqrt(statistics.fmean([r[2]**2 for r in rows])),math.sqrt(statistics.fmean([r[3]**2 for r in rows]))))
print()
print('== 1b A/A (aa-heldout-sonnet, cb96996 twice)')
aa='aa-heldout-sonnet-5-5-20261206'
allr={}
for s in SOURCES:
    r=ratios_from(costs(aa,'candidate',s),costs(aa,'baseline',s)); allr.update(r)
    R,p=prim(r); print('  ',s,'R=%.3f p=%.4f'%(R,p), ' per-task', ' '.join('%.2f'%v for v in r.values()))
R,p=prim(allr); print('   all 24 R=%.3f p=%.4f(z approx)'%(R,p))
cr={k:v for k,v in allr.items() if SRC[k]!='automationbench'}
R,p=prim(cr); print('   coding 16 R=%.3f p=%.4f'%(R,p))
print()
print('== 1c pseudo-A/A: all 21 pairs of the 7 held-out Shellmode slots (pairs include real treatment differences)')
for m in ('opus','sonnet'):
    for s in SOURCES+('all',):
        Rs=[];ps=[]
        sl=HO_SLOTS[m]
        for i in range(7):
            for j in range(i+1,7):
                a=costs(*sl[i],None if s=='all' else s); b=costs(*sl[j],None if s=='all' else s)
                R,p=prim(ratios_from(a,b)); Rs.append(abs(math.log(R))); ps.append(p)
        print('  ',m,s,'|log R| median %.3f max %.3f (R out to x%.3f); pairs with p<0.05: %d/21; pairs with |R-1|>=0.10: %d'%(statistics.median(Rs),max(Rs),math.exp(max(Rs)),sum(p<0.05 for p in ps),sum(math.exp(x)>=1/0.9 or math.exp(-x)<=0.9 for x in Rs)))
