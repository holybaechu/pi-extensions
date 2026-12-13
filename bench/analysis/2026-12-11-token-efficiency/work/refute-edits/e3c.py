import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
SKIP=re.compile(r"python3? - <<|^p=|^assert |^s=|^open\(|^with open|^cd ")
out=collections.Counter(); ex=collections.defaultdict(list)
byrun=collections.defaultdict(list)
for run,turn,idx,tool,cmd,aj,res in db.execute("select run,turn,idx,tool,cmd,args_json,result from calls order by run,turn,idx"):
    if run in RUNS: byrun[run].append((turn,(run,turn,idx) in EDIT,cmd or aj,res or ''))
for run,cl in byrun.items():
    R=RUNS[run]; g=(R['model'],R['source'],R['arm'])
    for i,(turn,ise,cmd,res) in enumerate(cl):
        if not ise: continue
        mine={l.strip() for l in cmd.replace('\n','\n').split('\n') if len(l.strip())>=25 and not SKIP.search(l.strip())}
        # text visible elsewhere before: results of earlier calls (original file views)
        seen_res='\n'.join(r for t,e,c,r in cl[:i])
        for t0,e0,c0,r0 in cl[:i]:
            if not e0 or t0>=turn: continue
            b={l.strip() for l in c0.replace('\n','\n').split('\n') if len(l.strip())>=25}
            own=[x for x in mine&b if x not in seen_res]
            if own:
                out[g]+=1; ex[g].append((run,t0,turn,own[0][:80])); break
for g in sorted(out): print(g,out[g],ex[g][:12] if g[1]=='swe-rebench' and g[2]=='candidate' else '')
