"""Self-truncation: | head / | tail / sed -n on listings and reads, per model, arm, source."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
LIST=re.compile(r'(^|[\s;(&|`$])(find|ls|tree|fd|git\s+ls-files|rg\s+--files|grep\s+-[A-Za-z]*[lL][A-Za-z]*|rg\s+-[A-Za-z]*l)\b')
READ=re.compile(r'(^|[\s;(&|])(cat|sed\s+-n|nl|less|pdftotext|strings|unzip\s+-p|head|tail)\b')
HEAD=re.compile(r'\|\s*head(?:\s+-n)?\s*(?:-?(\d+))?')
TAIL=re.compile(r'\|\s*tail(?:\s+-n)?\s+(\+?)-?(\d+)')
SEDN=re.compile(r"\|\s*sed\s+-n\s+['\"]?(\d+),(\d+)p")
def segs(cmd):
    # split top-level-ish on ; && || newline (not inside quotes: crude)
    return [s for s in re.split(r'\n|;|&&|\|\|',cmd) if s.strip()]
def code_cmds(tool,cmd,aj):
    if tool=='codemode':
        try: code=json.loads(aj).get('code','')
        except Exception: code=cmd or ''
        return re.findall(r'command:\s*[`"\'](.*?)[`"\']\s*[,}]',code,re.S) or [code]
    return [cmd or '']
runs=c.execute("select id,model,arm,source,task,status from runs where exp not like '%direct' and source!='automationbench'").fetchall()
info={r[0]:r for r in runs}
A=collections.defaultdict(collections.Counter)
ev=[]
for run,turn,idx,tool,cmd,aj,res in c.execute("select c.run,c.turn,c.idx,c.tool,c.cmd,c.args_json,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source!='automationbench' order by c.run,c.turn,c.idx"):
    _,model,arm,source,task,status=info[run]; g=(model,source,arm)
    res=res or ''
    nlines=len(res.rstrip('\n').split('\n')) if res.strip() else 0
    L,bl=blocks(res)
    blens=[j-i for i,j,k in bl]
    for cm in code_cmds(tool,cmd,aj):
        for s in segs(cm):
            lst=bool(LIST.search(s.split('|')[0])); rd=(not lst) and bool(READ.search(s.split('|')[0]))
            kind='list' if lst else 'read' if rd else None
            if not kind: continue
            A[g][kind+'_segs']+=1
            h=HEAD.search(s); t=TAIL.search(s); sn=SEDN.search(s)
            if h:
                N=int(h.group(1) or 10); A[g][kind+'_head']+=1
                full=(N in blens) or nlines==N or (nlines>=N and kind=='list' and any(b==N for b in blens))
                if kind=='list': A[g]['list_head_exactN']+=full
                ev.append(dict(run=run,turn=turn,idx=idx,model=model,arm=arm,source=source,task=task,status=status,kind=kind,op='head',N=N,full=full,seg=s.strip()[:200]))
            if t:
                A[g][kind+('_tailplus' if t.group(1) else '_tail')]+=1
                ev.append(dict(run=run,turn=turn,idx=idx,model=model,arm=arm,source=source,task=task,status=status,kind=kind,op='tail+' if t.group(1) else 'tail',N=int(t.group(2)),full=None,seg=s.strip()[:200]))
            if sn and kind=='list':
                A[g]['list_sedn']+=1
                ev.append(dict(run=run,turn=turn,idx=idx,model=model,arm=arm,source=source,task=task,status=status,kind=kind,op='sedn',N=int(sn.group(2)),full=None,seg=s.strip()[:200]))
json.dump(ev,open('D:/Projects/epsilon/.audit/edge3/work/d-listing/st_events.json','w'))
nr=collections.Counter((r[1],r[3],r[2]) for r in runs)
print('per run: list_segs list_head list_head_exactN list_tail list_tail+ list_sedn | read_segs read_head read_tail')
for g in sorted(A):
    a=A[g]; n=nr[g]
    print(g, n, ' '.join(f"{k}={a[k]/n:.2f}" for k in ['list_segs','list_head','list_head_exactN','list_tail','list_tailplus','list_sedn','read_segs','read_head','read_tail','read_tailplus']))
