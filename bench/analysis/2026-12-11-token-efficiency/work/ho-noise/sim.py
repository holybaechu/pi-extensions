import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from common import *
rng=random.Random(11)
def resid(groups):
    out=[]
    for g in groups:
        if len(g)<2: continue
        l=[math.log(x) for x in g]; mu=statistics.fmean(l); k=math.sqrt(len(l)/(len(l)-1))
        out+= [(v-mu)*k for v in l]
    return out
def ho_pools(m, sources, stock=False):
    """task-specific residual pools from the 7 held-out Shellmode slots (21 runs per task)"""
    pools=[]
    for s in sources:
        slots=[costs(e,a,s) for e,a in HO_SLOTS[m]]
        if stock: slots+= [costs(HOCD[m],a,s) for a in ('default','codemode')]
        for t in sorted(slots[0]):
            pools.append((t,resid([sl[t] for sl in slots])))
    return pools
def conf_pools(m, sources):
    pools=[]
    for s in sources:
        cells=[costs(CONF[m],a,s) for a in ('candidate','default','codemode')]
        for t in sorted(cells[0]): pools.append((t,resid([c[t] for c in cells])))
    return pools
def pval(logs):
    if len(logs)<=12: return BS.sign_flip_p(logs)[0]
    return zp(logs)
def stat(xs, how):
    if how=='median': return statistics.median(xs)
    return statistics.fmean(xs)
def one_ab(pools, reps, delta, how='median', het=0.0, T=None):
    logs=[]
    T=T or len(pools)
    for i in range(T):
        _,pool=pools[i%len(pools)]
        eff=math.log(1-delta)+(rng.gauss(0,het) if het else 0)
        c=[rng.choice(pool)+eff for _ in range(reps)]; b=[rng.choice(pool) for _ in range(reps)]
        logs.append(stat(c,how)-stat(b,how))
    R=math.exp(statistics.fmean(logs)); p=pval(logs)
    return R,p,logs
def run(pools, reps, delta, N=3000, how='median', het=0.0, T=None):
    win=lt1=det=sig=0; lr=[]
    for _ in range(N):
        R,p,_=one_ab(pools,reps,delta,how,het,T)
        lr.append(math.log(R))
        win+= (R<=0.90 and p<0.05); lt1+= R<1; det+= (R<1 and p<0.05); sig+= p<0.05
    lr.sort()
    return dict(win=win/N, lt1=lt1/N, det=det/N, sig=sig/N, sd=statistics.stdev(lr), lo=math.exp(lr[int(.025*N)]), hi=math.exp(lr[int(.975*N)]), le90=sum(math.exp(x)<=0.9 for x in lr)/N)
if __name__=='__main__':
    what=sys.argv[1]
    if what=='validate':
        pools=ho_pools('opus',('swe-rebench','shellbench','automationbench'))
        d=[]
        for _ in range(40):
            _,_,logs=one_ab(pools,3,0.05)
            d.append((zp(logs),BS.sign_flip_p(logs)[0]))
        print('z vs benchmark random-flip p at n=24 (40 draws): max abs diff %.4f; disagree on p<0.05: %d'%(max(abs(a-b) for a,b in d),sum((a<.05)!=(b<.05) for a,b in d)))
        print(sorted(d)[:10])
    if what=='null':
        for m in ('opus','sonnet'):
            sc={'8 SWE (held-out tasks)':ho_pools(m,('swe-rebench',)),
                '8 SB (held-out tasks)':ho_pools(m,('shellbench',)),
                '16 coding (held-out SWE+SB)':ho_pools(m,('swe-rebench','shellbench')),
                '24 held-out (SWE+SB+AB)':ho_pools(m,('swe-rebench','shellbench','automationbench')),
                '8 SWE (confirm tasks, 3 arms pooled)':conf_pools(m,('swe-rebench',)),
                '20 coding (confirm tasks, 3 arms pooled)':conf_pools(m,('swe-rebench','shellbench'))}
            for name,pools in sc.items():
                r=run(pools,3,0.0,N=4000)
                print('%-6s %-42s null R: SD(log R) %.3f, 95%% [%.3f, %.3f], P(R<=0.90) %.3f, P(p<0.05) %.3f, P(win R<=.90&p<.05) %.4f'%(m,name,r['sd'],r['lo'],r['hi'],r['le90'],r['sig'],r['win']))
    if what=='power':
        for m in ('opus','sonnet'):
            pools=ho_pools(m,('swe-rebench','shellbench','automationbench'))
            for het in (0.0,0.05):
                for d in (0.03,0.05,0.10):
                    r=run(pools,3,d,N=3000,het=het)
                    print('%-6s 24x3 het=%.2f delta=%2d%%: P(win R<=.90&p<.05) %.3f | P(R<1) %.3f | P(R<1&p<.05) %.3f | P(R<=.90) %.3f | 95%% R [%.3f,%.3f]'%(m,het,d*100,r['win'],r['lt1'],r['det'],r['le90'],r['lo'],r['hi']))
    if what=='scan':
        # tasks needed (cycling the 24 held-out task noise pools) and reps needed, for P(R<1 & p<.05) >= 0.8
        sets={'24mix':('swe-rebench','shellbench','automationbench'),'coding':('swe-rebench','shellbench')}
        for m in ('opus','sonnet'):
          for sname,srcs in sets.items():
            pools=ho_pools(m,srcs)
            for how in ('median','mean'):
              for d in (0.03,0.05,0.10):
                line=[]
                for reps in (3,5,10):
                    for T in (16,24,48,72,96,144,192,288,384,576):
                        if T<len(pools) and sname=='24mix' and T!=16: pass
                        r=run(pools,reps,d,N=800,how=how,T=T)
                        if r['det']>=0.8:
                            line.append('reps=%d: T=%d (power %.2f)'%(reps,T,r['det'])); break
                    else: line.append('reps=%d: >576'%reps)
                print('%-6s %-6s %-6s delta=%2d%%: '%(m,sname,how,d*100)+' | '.join(line))
