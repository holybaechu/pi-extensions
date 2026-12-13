import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/ho-noise")
from power2 import *
for m in ('opus','sonnet'):
    for sname,srcs in (('24 mix',('swe-rebench','shellbench','automationbench')),('16 coding',('swe-rebench','shellbench'))):
        pools=ho_pools(m,srcs); T=len(pools)
        for how in ('median','mean'):
            out=[]
            for d in (0.03,0.05,0.10):
                for reps in (3,4,5,6,7,8,10,12,15,20,25,30,40,60):
                    sd=task_sd(pools,reps,how,N=2000)
                    if (Z*sd/abs(math.log(1-d)))**2<=T: out.append('%d%%: %d reps'%(d*100,reps)); break
                else: out.append('%d%%: >60 reps'%(d*100))
            print('%-6s %-9s (T=%d) %-6s reps for 80%%: %s'%(m,sname,T,how,' | '.join(out)))
