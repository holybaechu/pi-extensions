import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
calls=collections.defaultdict(list)
for run,turn,cmd,res,rc in c.execute("select c.run,c.turn,c.cmd,c.result,c.result_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.arm='candidate' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,cmd or '',res or '',rc))
MK=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: (\S+)\]')
def toks(cmd):
    return set(re.findall(r'([\w.-]+)/(?:\*|[\w .-]*)',cmd))
out=collections.defaultdict(collections.Counter)
bytask=collections.defaultdict(lambda:[0,0,0,0])
for run,cl in calls.items():
    i,m,arm,task,st,cost,nt=R[run]
    hascut=False
    for ci,(turn,cmd,res,rc) in enumerate(cl):
        mm=MK.search(res)
        if not mm: continue
        hascut=True
        f=mm.group(2)
        later=cl[ci+1:]
        if any(f in x[1] for x in later): k='opened_saved_log'
        elif later and (toks(cmd)&toks(later[0][1])): k='reread_same_dirs_next'
        elif not later: k='last_call'
        else: k='moved_on'
        out[m][k]+=1
        out[m]['omitted_lines']+=int(mm.group(1))
    b=bytask[(m,task)]
    if hascut: b[0]+=1; b[1]+=st=='solved'
    else: b[2]+=1; b[3]+=st=='solved'
for m in out: print(m,dict(out[m]))
# within-task: tasks with both cut and uncut runs
for m in ['opus','sonnet']:
    a=[0,0,0,0]
    for (mm,t),b in bytask.items():
        if mm==m and b[0] and b[2]:
            for j in range(4): a[j]+=b[j]
            print('  ',m,t[:25],b)
    print(m,'mixed tasks: cut runs solved %d/%d, uncut %d/%d'%(a[1],a[0],a[3],a[2]))
