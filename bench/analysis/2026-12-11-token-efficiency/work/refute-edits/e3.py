import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
CPT=2.4
byrun=collections.defaultdict(list)
for run,turn,idx,tool,cmd,aj,ac,res,err,ec in db.execute("select run,turn,idx,tool,cmd,args_json,arg_chars,result,is_error,exit_code from calls order by run,turn,idx"):
    if run in RUNS: byrun[run].append((turn,idx,tool,cmd or aj,ac,res or '',err,ec))
G=collections.defaultdict(collections.Counter)
for run,cl in byrun.items():
    R=RUNS[run]; g=(R['model'],R['source'],R['arm']); T=NT[run]; o,cw,cr=P[R['model']]
    bodies=[]
    for i,(turn,idx,tool,cmd,ac,res,err,ec) in enumerate(cl):
        later=max(0,T-turn-2); hn=1 if turn<T-1 else 0
        if (run,turn,idx) in EDIT:
            rem=max(0,ac-300)
            G[g]['gross']+=rem/CPT*(hn*cw+later*cr)/1e6
            G[g]['n']+=1
            # body lines
            lines={l.strip() for l in cmd.replace('\n','\n').split('\n') if len(l.strip())>=30}
            bodies.append((turn,lines))
        # dependent: later call (any) whose cmd contains >=1 long line from earlier edit body by a DIFFERENT turn, and is itself an edit
        if (run,turn,idx) in EDIT and bodies:
            mine={l.strip() for l in cmd.replace('\n','\n').split('\n') if len(l.strip())>=30}
            for t0,b in bodies[:-1]:
                if t0<turn and mine&b:
                    G[g]['dep']+=1; break
for g in sorted(G):
    print(g,'n',G[g]['n'],'gross carry of edit args beyond 300ch: $%.3f = %.2f%% of arm; edits reusing >=1 long line of an earlier edit: %d'%(G[g]['gross'],100*G[g]['gross']/ARM[g],G[g]['dep']))
