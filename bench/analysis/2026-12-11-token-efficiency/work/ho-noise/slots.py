import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from common import *
rng=random.Random(4)
# slot (experiment-arm) effect common to all tasks of a source: mean over tasks of (log slot median - mean over slots of log medians)
for m in ('opus','sonnet'):
    for s in ('swe-rebench','shellbench','automationbench'):
        slots=[costs(e,a,s) for e,a in HO_SLOTS[m]]
        tasks=sorted(slots[0])
        def effects(sl):
            eff=[0]*7
            for t in tasks:
                l=[math.log(med(x[t])) for x in sl]; mu=statistics.fmean(l)
                for i in range(7): eff[i]+= (l[i]-mu)/len(tasks)
            return eff
        obs=effects(slots); ob=statistics.pvariance(obs)
        # permutation: shuffle runs of each task across slots
        B=3000; hit=0
        for _ in range(B):
            perm=[{} for _ in range(7)]
            for t in tasks:
                pool=[x for sl in slots for x in sl[t]]; rng.shuffle(pool)
                for i in range(7): perm[i][t]=pool[3*i:3*i+3]
            hit+= statistics.pvariance(effects(perm))>=ob
        print('%-6s %-15s slot effects (x, geomean over tasks vs 7-slot mean): %s | SD %.3f | permutation p=%.4f'%(m,s,' '.join('%.3f'%math.exp(e) for e in obs),math.sqrt(ob),hit/B))
print('slot order:',[e[11:]+'/'+a for e,a in HO_SLOTS['opus']],[e[11:]+'/'+a for e,a in HO_SLOTS['sonnet']])
