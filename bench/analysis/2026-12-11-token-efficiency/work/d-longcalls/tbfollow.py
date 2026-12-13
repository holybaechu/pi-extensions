# For build/test calls on SWE (all arms): is the status ambiguous, and what does the next call do?
import sys,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-exec')
from cls import load,c,P
from collections import defaultdict,Counter
runs,nturn,calls=load()
tc={(r,i):(cost) for r,i,cost in c.execute("select run,idx,cost from turns")}
FAILTXT=re.compile(r"BUILD FAILURE|\bFAILED\b|\bFAIL\b|error\[|error:|ERROR\]|panicked|Failures: [1-9]|Errors: [1-9]|COMPILATION ERROR|cannot find symbol|exit status [1-9]",re.I)
OKTXT=re.compile(r"BUILD SUCCESS|\bok\b|passed|Tests run: \d+, Failures: 0, Errors: 0|test result: ok|\bPASS\b|Finished",re.I)
PROBE=re.compile(r"echo[^\n;|&]*\$\?|PIPESTATUS|surefire-reports|\.log\b|/tmp/\S+\.(txt|out)|ls\s+\S*target",re.I)
def core(s):
    m=re.search(r"\b(mvnw?|gradlew?|cargo|go|pytest|npm|pnpm|yarn|npx|vitest|jest|tsc|make|tox)\b",s)
    if not m: return ''
    seg=re.split(r"\||;|&&|2>&1|>",s[m.start():])[0]
    seg=re.sub(r"\s-q\b|\s--quiet\b|\s-D\S+|\s--no-fail-fast|\s-o\s+\S+","",seg)
    return re.sub(r"\s+"," ",seg).strip()
by=defaultdict(list)
for x in calls: by[x['run']].append(x)
agg=defaultdict(Counter); dol=defaultdict(float); ex=defaultdict(list)
for run,xs in by.items():
    xs.sort(key=lambda x:x['turn'])
    _,m,arm,task,st,cost,_t=runs[run]
    k=(m,arm)
    for i,x in enumerate(xs):
        if not x['tb']: continue
        res=x['res']; body=re.sub(r"\n*Command exited with code \d+\s*$","",res).strip()
        piped=bool(re.search(r"(?<!\|)\|(?!\|)",x['s'].split('\n')[-1] if x['tool']=='bash' else x['s']))
        failt=bool(FAILTXT.search(body)); okt=bool(OKTXT.search(body))
        nz=x['ex'] not in (0,None)
        empty = body=='' or body=='(no output)' or len(body)<40
        cls=('masked_fail' if (failt and not nz and piped) else 'shown_fail' if nz else 'empty' if empty else 'ok_text' if okt else 'other')
        agg[k]['tb']+=1; agg[k][cls]+=1
        # next call in a later turn
        nxt=[y for y in xs[i+1:] if y['turn']>x['turn']][:1]
        if nxt:
            y=nxt[0]
            same = core(y['s'])==core(x['s']) and core(x['s'])!='' and y['tb']
            probe = bool(PROBE.search(y['s'])) and not y['tb']
            if cls in('empty','other') and (same or probe):
                agg[k][cls+'_then_'+('rerun' if same else 'probe')]+=1
                dol[k]+=tc.get((run,y['turn']),0)
                ex[k].append((run,x['turn'],y['turn'],cls,x['s'][:110].replace('\n',' / '),'=>',y['s'][:110].replace('\n',' / '),body[:60].replace('\n',' / ')))
tot={}
for r in runs.values(): tot.setdefault((r[1],r[2]),0); tot[(r[1],r[2])]+=r[5]
for k in sorted(agg): print(k,dict(agg[k]),'followup$',round(dol[k],4),'%',round(100*dol[k]/tot[k],2))
for k in sorted(ex):
    print(k)
    for e in ex[k]: print('  ',e)
