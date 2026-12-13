# environment friction in coding-task results; per hit $ = call's share of its turn (output+cache read) + result cost
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load()
F=[('cmd_not_found',r"command not found|: not found\b|No such file or directory.*(?:python|node|pdftotext|java|mvn)\b|executable file not found"),
   ('missing_dep',r"No module named|ModuleNotFoundError|Cannot find module|ImportError: |could not find artifact|Could not resolve dependencies|cannot find package|unresolved import"),
   ('network',r"Could not resolve host|Network is unreachable|Connection refused|Temporary failure in name resolution|ENOTFOUND|ECONNREFUSED|EAI_AGAIN|Failed to connect|offline mode|Cannot access .* in offline|failed to download|Connection timed out|SSL"),
   ('wrong_dir',r"cd: .*No such file|can't open file|No such file or directory|not a git repository|could not find `Cargo.toml`|no go files|does not contain a pom|there is no POM|ENOENT"),
   ('permission',r"Permission denied|EACCES|Operation not permitted|read-only file system"),
   ('timeout',r"timed out|Timeout after|Command timed out|\bkilled\b|exit code 124|exited with code 137"),
   ('toolchain',r"Unsupported class file major version|release version \d+ not supported|requires (?:Python|node|go) \d|toolchain|incompatible|checkstyle|jacoco|spotless|rat check|license header"),
]
F=[(k,re.compile(p,re.I)) for k,p in F]
byturn=defaultdict(int)
for x in calls: byturn[(x['run'],x['turn'])]+=1
A=defaultdict(lambda:defaultdict(float)); S=defaultdict(list)
for x in calls:
    r=runs[x['run']]; m,arm,src=r[1],r[2],r[4]
    res=x['res']
    # only look at error-looking lines, skip file-content reads: require the hit line to not be source code
    for k,p in F:
        mm=p.search(res)
        if not mm: continue
        line=res[max(0,res.rfind('\n',0,mm.start())):res.find('\n',mm.end()) if res.find('\n',mm.end())>0 else len(res)]
        if re.match(r"\s*\d*[-:]?\s*(?://|#|\*|import|from|def |public|private|\"|')",line.strip()) : continue
        usd=turn_cost(x['run'],x['turn'],nt)/byturn[(x['run'],x['turn'])]+result_cost(x['run'],x['turn'],x['rc'],m,src,nt)
        a=A[(m,src,arm)]; a[k+'_n']+=1; a[k+'_usd']+=usd; a[k+'_s']+=x['ms']/1000
        S[k].append((m,arm,src,x['run'],x['turn'],line.strip()[:150]))
        break
cost=defaultdict(float);n=defaultdict(int)
for r in runs.values(): cost[(r[1],r[4],r[2])]+=r[6]; n[(r[1],r[4],r[2])]+=1
for key in sorted(A):
    a=A[key]; tot=sum(a[k+'_usd'] for k,_ in F)
    print(key,'n_runs',n[key],' '.join(f"{k}:{int(a[k+'_n'])}/${a[k+'_usd']:.3f}" for k,_ in F),f"total ${tot/n[key]:.4f}/run {100*tot/cost[key]:.2f}%")
import random; random.seed(3)
for k in S:
    print('=====',k,len(S[k]))
    for s in random.sample(S[k],min(10,len(S[k]))): print('  ',s)
