import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from sim import *
import sim
Z=1.959964+0.841621
def task_sd(pools, reps, how, N=4000):
    """SD over (tasks x draws) of the per-task null log ratio, i.e. what one task contributes"""
    v=[]
    for t,pool in pools:
        xs=[]
        for _ in range(N//len(pools)+50):
            c=[rng.choice(pool) for _ in range(reps)]; b=[rng.choice(pool) for _ in range(reps)]
            xs.append(stat(c,how)-stat(b,how))
        v.append(statistics.fmean([x*x for x in xs]))
    return math.sqrt(statistics.fmean(v))
if len(sys.argv)>1 and sys.argv[1]=='gapnull':
    # null for the held-out Opus/Sonnet SWE codemode gap
    for m in ('opus','sonnet'):
        pools=ho_pools(m,('swe-rebench',),stock=True)   # 21 Shellmode + 6 stock residuals per task
        obs1={'opus':1.246,'sonnet':1.230}[m]; obs7={'opus':1.148,'sonnet':0.990}[m]
        N=20000; ge1=ge7=0; s1=[];s7=[]
        for _ in range(N):
            l1=[];l7=[]
            for t,pool in pools:
                cm=statistics.median([rng.choice(pool) for _ in range(3)])
                sh=[statistics.median([rng.choice(pool) for _ in range(3)]) for _ in range(7)]
                l1.append(sh[0]-cm); l7.append(statistics.median(sh)-cm)
            r1=math.exp(statistics.fmean(l1)); r7=math.exp(statistics.fmean(l7)); s1.append(r1); s7.append(r7)
            ge1+= r1>=obs1; ge7+= r7>=obs7
        print('%s SWE null (task-specific rep noise, no true difference): one-exp R>=%.3f in %.4f of draws (two-sided %.4f); 7-slot-median R>=%.3f in %.4f (two-sided %.4f); null SD log R one-exp %.3f, 7-median %.3f'%(m,obs1,ge1/N,2*ge1/N,obs7,ge7/N,2*ge7/N,statistics.stdev(map(math.log,s1)),statistics.stdev(map(math.log,s7))))
    # leave-one-out on Opus 7-slot median vs codemode
    def slotmed(m,s):
        slots=[costs(e,a,s) for e,a in HO_SLOTS[m]]
        return {t:[med([med(sl[t]) for sl in slots])] for t in slots[0]}
    hb=costs(HOCD['opus'],'codemode','swe-rebench'); r=ratios_from(slotmed('opus','swe-rebench'),hb)
    for t in r:
        rr={k:v for k,v in r.items() if k!=t}; R,p=prim(rr); print('  drop %-32s R=%.3f p=%.4f'%(t[:32],R,p))
    print('  per-task 7-median/codemode:',{k[:14]:round(v,3) for k,v in r.items()})
    # observed SD of per-task log ratios vs noise-only expectation
    for m in ('opus','sonnet'):
        pools=ho_pools(m,('swe-rebench',),stock=True)
        sd_noise=task_sd(pools,3,'median')
        for lab,cand,base in (('held-out one-exp',costs(HOCD[m],'candidate','swe-rebench'),costs(HOCD[m],'codemode','swe-rebench')),('confirm',costs(CONF[m],'candidate','swe-rebench'),costs(CONF[m],'codemode','swe-rebench'))):
            l=[math.log(v) for v in ratios_from(cand,base).values()]
            print('  %s %s vs codemode: SD of per-task log ratio %.3f; noise-only expectation (held-out pools) %.3f'%(m,lab,statistics.stdev(l),sd_noise))
if len(sys.argv)>1 and sys.argv[1]=='scan':
    sets={'24 held-out mix':('swe-rebench','shellbench','automationbench'),'16 coding':('swe-rebench','shellbench'),'8 SWE':('swe-rebench',),'8 SB':('shellbench',)}
    for m in ('opus','sonnet'):
        for sname,srcs in sets.items():
            pools=ho_pools(m,srcs)
            for how in ('median','mean'):
                for reps in (3,5,10):
                    sd=task_sd(pools,reps,how)
                    need={d: math.ceil((Z*sd/abs(math.log(1-d)))**2) for d in (0.03,0.05,0.10)}
                    needh={d: math.ceil((Z*math.sqrt(sd**2+0.05**2)/abs(math.log(1-d)))**2) for d in (0.03,0.05,0.10)}
                    print('%-6s %-16s %-6s reps=%2d per-task SD %.3f | tasks for 80%%: 3%% %4d, 5%% %4d, 10%% %3d | with effect SD 0.05 across tasks: %4d, %4d, %3d'%(m,sname,how,reps,sd,need[.03],need[.05],need[.1],needh[.03],needh[.05],needh[.1]))
if len(sys.argv)>1 and sys.argv[1]=='check':
    # spot-check analytic task counts by direct simulation of the benchmark statistic
    for m,T,reps,how,d in (('opus',60,3,'median',0.05),('opus',42,3,'mean',0.05),('sonnet',100,3,'median',0.05),('opus',24,10,'mean',0.05)):
        pools=ho_pools(m,('swe-rebench','shellbench','automationbench'))
        r=run(pools,reps,d,N=1500,how=how,T=T); print(m,T,reps,how,d,'P(R<1&p<.05)=%.3f'%r['det'])
