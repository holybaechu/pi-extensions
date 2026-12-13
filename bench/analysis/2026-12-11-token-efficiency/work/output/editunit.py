# Like-for-like edit step: syntax chars per replacement op (python replace script vs edit tool vs codemode tools.edit), and old/new ratio.
import sqlite3,re,collections,json,sys
sys.path.insert(0,'.')
from args import split_call, db, P
agg=collections.defaultdict(collections.Counter)
for rid,model,arm,src in db.execute("select id,model,arm,source from runs where exp not like '%direct' and source!='automationbench'"):
    for tool,aj,cmd in db.execute("select tool,args_json,cmd from calls where run=?",(rid,)):
        sp=split_call(tool,aj)
        if tool=='bash': ops=len(re.findall(r"\.replace\(",cmd)) if sp['old'] or sp['new'] else 0; kind='py-replace'
        elif tool=='edit': ops=len(json.loads(aj).get('edits') or [1]); kind='edit-tool'
        elif tool=='codemode': ops=len(re.findall(r"oldText",cmd)); kind='code-edit'
        else: continue
        if not ops: continue
        a=agg[(model,arm,kind)]
        a['calls']+=1;a['ops']+=ops;a['old']+=sp['old'];a['new']+=sp['new']
        a['ovh']+=sum(sp[x] for x in ('boiler','heredoc','keys','code','cd','timeout'))
for k in sorted(agg):
    a=agg[k];print(*k,'calls',a['calls'],'ops',a['ops'],'old/op %d new/op %d syntax/op %d old share %.0f%%'%(a['old']/a['ops'],a['new']/a['ops'],a['ovh']/a['ops'],100*a['old']/(a['old']+a['new'])))
