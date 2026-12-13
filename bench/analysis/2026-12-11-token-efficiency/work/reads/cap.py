import sys,collections,json,re
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/reads')
from base import *; from cls import *; from lines import norm
c=db()
MK=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: ([^\]]+)\]')
PATHS=re.compile(r'[\w./-]+\.[A-Za-z]{1,5}\b')
ev=[]
for run,model,arm,source,task,rep,status,cost,turns in runs(c,"r.arm='candidate' and r.exp not like '%direct'"):
    calls=c.execute("select turn,idx,tool,cmd,args_json,result from calls where run=? order by turn,idx",(run,)).fetchall()
    N=c.execute("select count(*) from turns where run=?",(run,)).fetchone()[0]
    for k,(turn,idx,tool,cmd,aj,res) in enumerate(calls):
        m=MK.search(res or '')
        if not m: continue
        lab,ks=classify_call(tool,cmd,aj)
        omitted=int(m.group(1)); logf=m.group(2).strip()
        shown=set(norm(l) for l in res.split('\n') if len(norm(l))>=8)
        files=set(p for p in PATHS.findall(cmd) if not p.startswith('-'))
        nxt=calls[k+1:k+4]
        action='moved_on'; detail=''
        newch=0; repch=0; nxtch=0
        for t2,i2,tool2,cmd2,aj2,res2 in nxt[:2]:
            base=logf.split('/')[-1]
            if base in (cmd2 or '') or 'pi-bash-' in (cmd2 or ''):
                action='opened_log'; detail=cmd2[:160]; 
            elif files and any(f.split('/')[-1] in (cmd2 or '') for f in files) and action=='moved_on':
                lab2,_=classify_call(tool2,cmd2,aj2)
                if lab2 not in ('test','py_write','edit'):
                    action='reread_same_file'; detail=cmd2[:160]
            if action!='moved_on':
                ls=[norm(l) for l in (res2 or '').split('\n') if len(norm(l))>=8]
                nxtch=len(res2 or '')
                repch=sum(len(l) for l in ls if l in shown); newch=sum(len(l) for l in ls if l not in shown)
                break
        w,r=tokcost(model,len(res),turn,N)
        ev.append(dict(run=run,model=model,source=source,task=task,turn=turn,lab=lab,omitted=omitted,rc=len(res),action=action,detail=detail,cmd=cmd[:200],nxtch=nxtch,repch=repch,newch=newch,cost=w+r,status=status,multi=len(files)>1))
json.dump(ev,open('D:/Projects/epsilon/.audit/edge3/work/reads/cap_events.json','w'),indent=0)
agg=collections.defaultdict(list)
for e in ev: agg[(e['model'],e['source'])].append(e)
for g,L in sorted(agg.items()):
    print(g,'cuts',len(L),'runs with cut',len(set(e['run'] for e in L)),'actions',collections.Counter(e['action'] for e in L),'labels',collections.Counter(e['lab'] for e in L).most_common(5),'multi-file cmd',sum(e['multi'] for e in L))
    for a in ('reread_same_file','opened_log'):
        S=[e for e in L if e['action']==a]
        if S: print('   ',a,'next-call chars',sum(e['nxtch'] for e in S),'of which already shown',sum(e['repch'] for e in S),'new',sum(e['newch'] for e in S))
    print('   omitted lines median',sorted(e['omitted'] for e in L)[len(L)//2],'mean shown chars',sum(e['rc'] for e in L)//len(L))
