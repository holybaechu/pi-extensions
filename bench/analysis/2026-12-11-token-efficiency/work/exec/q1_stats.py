import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
A=defaultdict(lambda:defaultdict(float))
for x in calls:
    r=runs[x['run']]; m,arm=r[1],r[2]; k=x['cls'] or 'other'
    a=A[(m,arm)]
    a[k+'_n']+=1; a[k+'_s']+=x['ms']/1000; a[k+'_ch']+=x['rc']; a[k+'_usd']+=result_cost(x['run'],x['turn'],x['rc'],m,'swe-rebench',nt)
    if x['cls'] in('test','build'):
        a['tb_err']+=x['err']; a['tb_filt']+=bool(x['filt']); a['tb_quiet']+=('quiet' in x['filt'])
        a['tb_tail']+=('tail' in x['filt']); a['tb_grep']+=('grep' in x['filt']); a['tb_head']+=('head' in x['filt']); a['tb_log']+=('log' in x['filt'])
        a['tb_big']+=x['rc']>10000
        a['tb_trunc']+=bool(re.search(r"Full output|full output|truncated|lines? omitted|\[\d+ lines",x['res'][-600:]+x['res'][:300]))
nrun=defaultdict(int); cost=defaultdict(float)
for r in runs.values(): nrun[(r[1],r[2])]+=1; cost[(r[1],r[2])]+=r[6]
print("per run means, SWE-rebench (24 runs per cell)")
print("model arm | test n/s/kch/$ | build n/s/kch/$ | other n/s/kch/$ | $run | tb: err filt quiet tail grep head log >10k trunc")
for key in sorted(A):
    a=A[key]; n=nrun[key]
    f=lambda k: f"{a[k+'_n']/n:.1f}/{a[k+'_s']/n:.0f}/{a[k+'_ch']/n/1000:.1f}/{a[k+'_usd']/n:.4f}"
    print(key, f('test'), f('build'), f('other'), f"{cost[key]/n:.3f}", *[int(a['tb_'+z]) for z in 'err filt quiet tail grep head log big trunc'.split()], 'of', int(a['test_n']+a['build_n']))
print("\nper task test+build calls per run and seconds")
T=defaultdict(lambda:[0,0,0,0])
for x in calls:
    if x['cls'] in('test','build'):
        r=runs[x['run']]; t=T[(r[1],r[3][:18],r[2])]; t[0]+=1/3; t[1]+=x['ms']/3000; t[2]+=x['rc']/3
for k in sorted(T): print(k, f"{T[k][0]:.1f} calls {T[k][1]:.0f}s {T[k][2]/1000:.1f}kch")
