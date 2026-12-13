import sqlite3,re,collections,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(5,0.2),'sonnet':(2.5,0.1)}
runs={r[0]:r[1:] for r in c.execute("select id,model,source,cost,turns from runs where arm='candidate' and source in ('swe-rebench','shellbench')")}
CPT=2.5
def kind(cmd):
    h=cmd[:300]
    if re.search(r"\bcat\s*(>|<<)[^\n]*(>|<<)",h) or re.search(r"\bcat\s+>\s*\S+",h) or re.search(r"\btee\s",h): return 'heredoc'
    if re.search(r"python3?\s+(-\s*)?<<",h) or re.search(r"python3?\s+-c",h):
        body=cmd
        if re.search(r"open\([^)]*['\"]w|write_text|\.write\(|\.save\(",body): return 'pywrite'
        return 'pyother'
    return 'other'
agg=collections.defaultdict(lambda:collections.defaultdict(float)); cnt=collections.Counter(); samples=collections.defaultdict(list)
for run,turn,cmd,ac in c.execute("select run,turn,cmd,arg_chars from calls where arg_chars>=1500"):
    if run not in runs: continue
    m,s,cost,N=runs[run]
    k=kind(cmd or '')
    tok=ac/CPT
    w,r=P[m]
    later_reads=max(0,N-turn-2)
    written = turn<N-1
    usd=(tok*w*written+tok*r*later_reads)/1e6
    agg[(m,s)][k]+=usd; cnt[(m,s,k)]+=1
    samples[k].append((run,turn,(cmd or '')[:120].replace('\n','|')))
for (m,s),d in sorted(agg.items()):
    tot=sum(runs[r][2] for r in runs if runs[r][0]==m and runs[r][1]==s)
    print(m,s,{k:'%.1f%% n=%d'%(100*v/tot,cnt[(m,s,k)]) for k,v in d.items()})
import random;random.seed(1)
for k,v in samples.items():
    print('==',k,len(v))
    for x in random.sample(v,min(6,len(v))): print(x)
