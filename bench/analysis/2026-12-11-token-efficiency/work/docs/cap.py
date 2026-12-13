import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/docs")
from common import *
c=conn()
R={r[0]:r for r in runs(c)}
calls=collections.defaultdict(list)
for run,turn,idx,cmd,res,rc in c.execute("select c.run,c.turn,c.idx,c.cmd,c.result,c.result_chars from calls c join runs r on r.id=c.run where r.source='shellbench' and r.exp not like '%direct' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,cmd or '',res or '',rc))
MK={'candidate':re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: (\S+)\]'),
    'default':re.compile(r'\[Showing lines? [^\]]*Full output: (\S+)\]'),
    'codemode':re.compile(r'truncated output|tokens truncated')}
ev=[]
for run,cl in calls.items():
    i,m,arm,task,st,cost,nt=R[run]
    for ci,(turn,cmd,res,rc) in enumerate(cl):
        mm=MK[arm].search(res)
        if not mm: continue
        # what got cut: classify lines of whole result
        cls=collections.Counter(line_class(l) for l in res.split('\n'))
        kind='listing' if cls['list']>cls['content'] else 'docs'
        nxt=cl[ci+1][1] if ci+1<len(cl) else ''
        logf=re.findall(r'/tmp/pi-[\w.-]+',res)
        opened_log=any(any(f in x[1] for f in logf) for x in cl[ci+1:]) if logf else False
        omitted=int(mm.group(1)) if arm=='candidate' else 0
        ev.append((m,arm,run,task[:22],st,turn,kind,omitted,rc,opened_log,nxt[:160].replace('\n','⏎')))
cnt=collections.Counter((e[0],e[1]) for e in ev)
print(cnt)
for m in ['opus','sonnet']:
  for arm in ['candidate','default','codemode']:
    E=[e for e in ev if e[0]==m and e[1]==arm]
    if not E: continue
    runs_with=set(e[2] for e in E)
    nr=sum(1 for r in R.values() if r[1]==m and r[2]==arm)
    solved_with=sum(1 for r in runs_with if R[r][4]=='solved')
    solved_without=sum(1 for r in R.values() if r[1]==m and r[2]==arm and r[0] not in runs_with and r[4]=='solved')
    print(m,arm,'events',len(E),'runs',len(runs_with),'/',nr,'solved w/ cut',solved_with,'/',len(runs_with),'solved w/o',solved_without,'/',nr-len(runs_with),
          'kinds',collections.Counter(e[6] for e in E),'opened log',sum(e[9] for e in E))
for e in ev:
    if e[1]=='candidate': print(e)
