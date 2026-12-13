# cost of turns that only run build/test (no edit in the same call), split output vs cache read; and edit->test adjacency
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
byturn=defaultdict(list)
for x in calls: byturn[(x['run'],x['turn'])].append(x)
A=defaultdict(lambda:defaultdict(float))
for (run,t),L in byturn.items():
    r=runs[run]; k=(r[1],r[2]); co,cr,cw,out,ms=nt[run][t]
    has_tb=any(x['cls'] in('test','build') for x in L)
    pure=all(x['cls'] in('test','build') and not x['mod'] for x in L)
    combo=has_tb and any(x['mod'] for x in L)
    a=A[k]
    if pure: a['pure_n']+=1; a['pure_out']+=co; a['pure_read']+=cr; a['pure_write']+=cw; a['pure_outtok']+=out
    if combo: a['combo_n']+=1
    if has_tb: a['tb_turns']+=1
    # previous turn was an edit-only turn?
    if pure and (run,t-1) in byturn and all(x['mod'] for x in byturn[(run,t-1)]): a['edit_then_test']+=1; a['ett_usd']+=co+cr
cost=defaultdict(float)
for r in runs.values(): cost[(r[1],r[2])]+=r[6]
for k in sorted(A):
    a=A[k]; p=a['pure_out']+a['pure_read']
    print(k,f"turns with build/test {a['tb_turns']/24:.2f}/run; pure test turns {a['pure_n']/24:.2f}/run out ${a['pure_out']/24:.4f} read ${a['pure_read']/24:.4f} (={100*p/cost[k]:.1f}% of arm) avg out tok {a['pure_outtok']/max(1,a['pure_n']):.0f}; edit+test same call {a['combo_n']/24:.2f}/run; pure test right after edit-only turn {a['edit_then_test']/24:.2f}/run ${a['ett_usd']/24:.4f} ({100*a['ett_usd']/cost[k]:.1f}%)")
