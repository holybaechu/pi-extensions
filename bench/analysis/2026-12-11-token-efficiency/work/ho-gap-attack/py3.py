import sqlite3,re
from collections import defaultdict,Counter
for db in ['heldout','edge3']:
    c=sqlite3.connect(f'D:/Projects/epsilon/.audit/edge3/{db}.db')
    for model in ['opus','sonnet']:
        out=Counter(); runs=defaultdict(set); uses=Counter()
        for rid,arm,task,cmd,res,ec in c.execute("select r.id,r.arm,r.task,k.cmd,k.result,k.exit_code from calls k join runs r on r.id=k.run where r.model=? and r.source='swe-rebench' and r.exp not like '%direct%'",(model,)):
            cmd=cmd or ''; res=res or ''
            if 'python' in cmd: uses[arm]+=1
            if re.search(r'python3?: (command )?not found|No such file or directory.*python|python3: not found',res):
                out[arm]+=1; runs[arm].add(rid)
        print(db,model,'py-uses',dict(uses),'py-notfound calls',dict(out),'runs',{k:len(v) for k,v in runs.items()})
