# tightened SWE friction: pattern must be on an error-looking output line (not file content)
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
F=[('timeout',r"^Command timed out after \d+ seconds"),
   ('jdk_release',r"release version \d+ not supported|Unsupported class file major version"),
   ('lint_gate',r"\[(?:ERROR|WARN(?:ING)?)\].*(?:checkstyle|Checkstyle|jacoco|JaCoCo|spotless|revapi|apache-rat|license)|You have \d+ Checkstyle violation"),
   ('offline_resolve',r"Cannot access .* in offline mode|could not be resolved|Could not resolve dependencies|Could not resolve host|Network is unreachable|Temporary failure in name resolution"),
   ('cmd_not_found',r"command not found|executable file not found"),
   ('permission',r"Permission denied|EACCES|Operation not permitted"),
   ('wrong_dir',r"^(?:/bin/bash: line \d+: )?cd: .*No such file|could not find `Cargo.toml`|there is no POM|no Go files|not a git repository|^ERR_PNPM_NO_IMPORTER|No projects matched"),
]
F=[(k,re.compile(p,re.I|re.M)) for k,p in F]
byturn=defaultdict(int)
for x in calls: byturn[(x['run'],x['turn'])]+=1
A=defaultdict(lambda:defaultdict(float)); S=defaultdict(list)
for x in calls:
    r=runs[x['run']]; m,arm=r[1],r[2]
    for k,p in F:
        mm=p.search(x['res'])
        if not mm: continue
        usd=turn_cost(x['run'],x['turn'],nt)/byturn[(x['run'],x['turn'])]+result_cost(x['run'],x['turn'],x['rc'],m,'swe-rebench',nt)
        a=A[(m,arm)]; a[k+'_n']+=1; a[k+'_usd']+=usd; a[k+'_s']+=x['ms']/1000; a[k+'_runs']+=0
        S[k].append((m,arm,r[3][:14],x['run'],x['turn'],x['ms']//1000,round(usd,4),x['res'][mm.start():mm.start()+110].replace('\n',' ')))
        break
cost=defaultdict(float);n=defaultdict(int)
for r in runs.values(): cost[(r[1],r[2])]+=r[6]; n[(r[1],r[2])]+=1
for key in sorted(A):
    a=A[key]; tot=sum(a[k+'_usd'] for k,_ in F); sec=sum(a[k+'_s'] for k,_ in F)
    print(key,' '.join(f"{k}:{int(a[k+'_n'])}/${a[k+'_usd']:.3f}/{a[k+'_s']:.0f}s" for k,_ in F if a[k+'_n']),f"| total ${tot/n[key]:.4f}/run {100*tot/cost[key]:.2f}% {sec/n[key]:.0f}s/run")
for k in S:
    print('=====',k,len(S[k]))
    for s in S[k][:14]: print('  ',s)
