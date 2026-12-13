import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from common import *
def slotmed(m,s):
    slots=[costs(e,a,s) for e,a in HO_SLOTS[m]]
    return {t:[med([med(sl[t]) for sl in slots])] for t in slots[0]}
def line(name, logs, extra=''):
    R=math.exp(statistics.fmean(logs))
    p = BS.sign_flip_p(logs)[0] if len(logs)<=20 else BS.sign_flip_p(logs)[0]
    lo,hi,pge=boot_R(logs)
    neg=sum(l<0 for l in logs)
    # one-sample t on logs for reference
    n=len(logs); t=statistics.fmean(logs)/(statistics.stdev(logs)/math.sqrt(n))
    print('  %-58s n=%2d R=%.3f signflip p=%.4f | boot95 [%.3f,%.3f] P*(R>=1)=%.3f | cheaper on %d/%d | t=%.2f %s'%(name,n,R,p,lo,hi,pge,n-neg if False else neg,n,t,extra))
    return logs
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench','automationbench'):
    for base in ('codemode','default'):
        print('== %s %s: Shellmode vs %s  (R<1 = Shellmode cheaper; "cheaper on" counts tasks where Shellmode is cheaper)'%(m,s,base))
        hc=costs(HOCD[m],'candidate',s); hb=costs(HOCD[m],base,s)
        h1=[math.log(v) for v in ratios_from(hc,hb).values()]
        line('held-out, one experiment (c55632d, Pi 1.7.0)',h1, 'two-level boot95 [%.3f,%.3f]'%boot2(hc,hb)[:2])
        h7=[math.log(v) for v in ratios_from(slotmed(m,s),hb).values()]
        line('held-out, Shellmode = median of 7 slot medians',h7)
        cc=costs(CONF[m],'candidate',s); cb=costs(CONF[m],base,s)
        c1=ratios_from(cc,cb); cl=[math.log(v) for v in c1.values()]
        line('confirm (991f1b0, Pi 1.8.0)',cl, 'two-level boot95 [%.3f,%.3f]'%boot2(cc,cb)[:2])
        if s!='shellbench':
            line('pooled 16 (held-out one exp + confirm)',h1+cl)
            line('pooled 16 (held-out 7-slot median + confirm)',h7+cl)
        else:
            hr=ratios_from(hc,hb); 
            comb=[ (math.log(hr[t])+math.log(c1[t]))/2 if t in hr else math.log(c1[t]) for t in c1]
            line('combined 12 distinct tasks (overlap 8 averaged)',comb)
            line('naive 20 (overlap counted twice; not independent)',h1+cl)
        # heterogeneity: held-out vs confirm mean log ratio (different tasks unless SB)
        diff=statistics.fmean(h1)-statistics.fmean(cl)
        allv=h1+cl; rng=random.Random(3); B=20000; hits=0
        for _ in range(B):
            rng.shuffle(allv); d=statistics.fmean(allv[:len(h1)])-statistics.fmean(allv[len(h1):])
            hits+= abs(d)>=abs(diff)-1e-12
        print('  held-out minus confirm mean log ratio = %+.3f (x%.3f), permutation p=%.4f'%(diff,math.exp(diff),hits/B))
        if s=='shellbench':
            hr=ratios_from(hc,hb)
            pd=[math.log(hr[t])-math.log(c1[t]) for t in hr]
            print('  same 8 SB tasks, paired held-out minus confirm: mean %+.3f, signflip p=%.4f'%(statistics.fmean(pd),BS.sign_flip_p(pd)[0]))
