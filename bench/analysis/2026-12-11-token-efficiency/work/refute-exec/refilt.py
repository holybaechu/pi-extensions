import sys;sys.path.insert(0,'.')
from cls import *
runs,nt,calls=load()
EDIT=re.compile(r"sed\s+-i|cat\s*>|>\s*[\w./-]+\.(java|py|rs|go|ts|js|tsx|kt|xml|toml)\b|python3?\s+-\s*<<|<<H|git\s+(checkout|stash|apply|reset)|\bpatch\b|perl\s+-[pi]|cargo\s+fmt|tools\.(edit|write)|writeFile",re.I)
def core(s):
    s=re.sub(r"^cd\s+\S+\s*&&\s*","",s.strip())
    m=RUNNER.search(s)
    seg=s[m.start():]
    seg=re.split(r"\||;|&&|2>&1|>",seg)[0]
    seg=re.sub(r"\s-q\b|\s--quiet\b|\s-Dcheckstyle\.skip\S*|\s--no-fail-fast","",seg)
    return re.sub(r"\s+"," ",seg).strip()
by=defaultdict(list)
for x in sorted(calls,key=lambda x:(x['run'],x['turn'])): by[x['run']].append(x)
ev=[]
for run,xs in by.items():
    for i,x in enumerate(xs):
        if not x['tb'] or x['tool']=='codemode' and False: continue
        for j in range(i+1,min(i+4,len(xs))):
            y=xs[j]
            if y['tool'] in('edit','write') or EDIT.search(y['s']) and not y['tb']: break
            if y['tb'] and core(y['s'])==core(x['s']) and not EDIT.search(y['s'].split(core(y['s'])[:10])[0]):
                ev.append((run,x['turn'],y['turn'],round(y['ms']/1000),core(x['s'])[:90]));break
            if y['tb'] and EDIT.search(y['s']): break
for e in ev:
    r=runs[e[0]];print(r[1],r[2],r[3][:12],e)
