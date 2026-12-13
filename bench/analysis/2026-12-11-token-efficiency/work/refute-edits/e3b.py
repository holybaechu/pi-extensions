import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
want=sys.argv[1:3]
byrun=collections.defaultdict(list)
for run,turn,idx,tool,cmd,aj in db.execute("select run,turn,idx,tool,cmd,args_json from calls order by run,turn,idx"):
    if run in RUNS and (run,turn,idx) in EDIT: byrun[run].append((turn,cmd or aj))
for run,cl in byrun.items():
    R=RUNS[run]
    if [R['model'],R['arm']]!=want or R['source']!='swe-rebench': continue
    for i,(turn,cmd) in enumerate(cl):
        mine={l.strip() for l in cmd.split('\n') if len(l.strip())>=30}
        for t0,c0 in cl[:i]:
            b={l.strip() for l in c0.split('\n') if len(l.strip())>=30}
            if t0<turn and mine&b:
                x=sorted(mine&b,key=len)
                print(run,R['task'][:20],t0,'->',turn,len(x),'|',x[-1][:100]); break
