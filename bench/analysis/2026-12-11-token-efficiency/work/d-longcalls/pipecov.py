# Coverage of a PIPESTATUS epilogue: is the build/test pipeline the last top-level pipeline of the command?
import sys,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-exec')
from cls import load,RUNNER
from collections import Counter
runs,nturn,calls=load()
cnt=Counter()
for x in calls:
    r=runs[x['run']]
    if x['tool']!='bash' or not x['tb']: continue
    lines=[l for l in x['s'].strip().split('\n') if l.strip()]
    last=lines[-1].strip()
    stmt=re.split(r";|&&|\|\|",last)[-1].strip()
    piped=bool(re.search(r"(?<!\|)\|(?!\|)",last))
    k=(r[1],r[2])
    cnt[k,'tb']+=1
    if not piped: cnt[k,'last_not_piped']+=1; continue
    if last.startswith('(') or stmt.startswith('(') or last.endswith(')'): cnt[k,'subshell']+=1; continue
    if RUNNER.search(stmt): cnt[k,'covered']+=1
    else: cnt[k,'last_pipe_other']+=1
for k in sorted(set(a for a,_ in cnt)):
    print(k,{b:cnt[(k,b)] for b in ('tb','covered','subshell','last_pipe_other','last_not_piped')})
