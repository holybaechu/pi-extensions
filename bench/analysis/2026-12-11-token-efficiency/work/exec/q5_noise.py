# noise share of build/test output, by line category; char-weighted
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
N=[('ansi',re.compile(r"\x1b\[")),
   ('jvm_warn',re.compile(r"^(Picked up _JAVA_OPTIONS|WARNING: (A terminally|sun\.misc|Please consider|.*will be removed)|OpenJDK .*warning)")),
   ('download',re.compile(r"(Download(ing|ed)|Fetching|Resolving|Progress|Updating crates|Locking \d+ packages|Compiling [\w-]+ v\d|Checking [\w-]+ v\d|Fresh |Blocking waiting)",re.I)),
   ('pass_line',re.compile(r"(\bPASSED\b|\.\.\. ok$|^test .* ok$|^ok\s+\S+\s+[\d.]+s|--- PASS|✓|Tests run: \d+, Failures: 0, Errors: 0|^\s*PASS\b|\[INFO\] Running )")),
   ('stack_frame',re.compile(r"^\s+at [\w$.<>/]+\(|^\s+File \".*\", line \d+|^\s*at .*\(.*:\d+:\d+\)")),
   ('info_line',re.compile(r"^\[INFO\]")),
   ('lint_info',re.compile(r"\[(Indentation|EmptyLineSeparator|LineLength)\]|^warning: ")),
   ('progress',re.compile(r"(\r|[█▓░#=]{8,}|\d+%\|)")),
   ('blank',re.compile(r"^\s*$")),
]
tot=defaultdict(float); cat=defaultdict(lambda:defaultdict(float)); usd=defaultdict(float); usd_noise=defaultdict(float)
dup=defaultdict(float)
for x in calls:
    if x['cls'] not in('test','build'): continue
    r=runs[x['run']]; k=(r[1],r[2]); res=x['res']; tot[k]+=len(res)
    seen=set(); noise=0
    for line in res.split('\n'):
        L=len(line)+1
        for name,p in N:
            if p.search(line): cat[k][name]+=L; noise+=L; break
        else:
            if line in seen and len(line)>10: dup[k]+=L; noise+=L
        seen.add(line)
    rc=result_cost(x['run'],x['turn'],x['rc'],r[1],'swe-rebench',nt); usd[k]+=rc; usd_noise[k]+=rc*noise/max(1,len(res))
cost=defaultdict(float)
for r in runs.values(): cost[(r[1],r[2])]+=r[6]
for k in sorted(tot):
    print(k,'test/build chars',int(tot[k]),'noise share',round(100*(sum(cat[k].values())+dup[k])/tot[k],1),'%',' '.join(f"{n}:{100*v/tot[k]:.1f}" for n,v in sorted(cat[k].items(),key=lambda z:-z[1])),f"dup:{100*dup[k]/tot[k]:.1f}",
          f"| result $ {usd[k]:.3f} noise $ {usd_noise[k]:.3f} = {100*usd_noise[k]/cost[k]:.2f}% of arm cost")
