import sqlite3,collections,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
K={'swe-rebench':2.6,'shellbench':2.25,'automationbench':2.0}
runs={r[0]:r[1:] for r in c.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and arm='candidate'")}
N=dict(c.execute("select run,count(*) from turns group by run"))
T={(r[0],r[1]):r[2:] for r in c.execute("select run,idx,output,cache_read,cache_write,cost from turns")}
M=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^:]*: ([^\]\n]+)\]')
calls=collections.defaultdict(list)
for run,turn,idx,tool,cmd,res,rc in c.execute("select run,turn,idx,tool,cmd,result,result_chars from calls order by run,turn,idx"):
    if run in runs: calls[run].append((turn,idx,cmd or '',res or '',rc))
tot=collections.Counter(); 
for r,(m,a,s,cost) in runs.items(): tot[(m,s)]+=cost
add=collections.Counter(); save=collections.Counter(); savebound=collections.Counter()
for run,L in calls.items():
    m,a,s,cost=runs[run]; o,w,rr=PR[m]; k=K[s]; n=N[run]
    cut_turns=collections.defaultdict(list)
    for (t,i,cmd,res,rc) in L:
        mm=M.search(res)
        if mm:
            om=int(mm.group(1)); shown=res.count('\n')+1; cpl=len(res)/max(shown,1)
            oc=om*cpl
            add[(m,s)]+= oc/k*(w+rr*max(n-t-2,0))
            cut_turns[t].append(cmd)
    for t,cmds in cut_turns.items():
        nt=t+1
        if (run,nt) not in T: continue
        files=set(f for cmd in cmds for f in re.findall(r'[\w./-]+\.\w{1,5}\b',cmd) if len(f)>6)
        nxt=[x for x in L if x[0]==nt]
        if not nxt: continue
        allf=all(any(f in x[2] for f in files) for x in nxt)
        outp,cr,cw,tc=T[(run,nt)]
        # cost of the follow-up turn: its output, its cache read; its results write+later reads
        rescost=sum(x[4]/k*(w+rr*max(n-nt-2,0)) for x in nxt)
        turncost=outp*o+cr*rr
        if allf: save[(m,s)]+=turncost+rescost
        savebound[(m,s)]+=turncost+rescost
for key in sorted(tot):
    print(key,'nocap add %.2f%%'%(100*add[key]/tot[key]),'save(pure followup turns) %.2f%%'%(100*save[key]/tot[key]),'save(all next turns) %.2f%%'%(100*savebound[key]/tot[key]),'net(pure) %.2f%%'%(100*(add[key]-save[key])/tot[key]))
