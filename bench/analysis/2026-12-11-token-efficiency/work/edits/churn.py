import sys,json,sqlite3,re,collections
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from drive import ops_for_call
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
runs={r[0]:r[1:] for r in db.execute("select id,model,arm,source,status,cost from runs where source='swe-rebench'")}
per=collections.defaultdict(list)
for run,turn,idx,tool,cmd,aj in db.execute("select c.run,c.turn,c.idx,c.tool,c.cmd,c.args_json from calls c join runs r on r.id=c.run where r.source='swe-rebench' order by run,turn,idx"):
    for o in ops_for_call(tool,json.loads(aj),cmd):
        if o.get('kind') in('pair','whole') and not o['method'].endswith(('nowrite','other','dyn')):
            per[run].append((turn,o))
agg=collections.defaultdict(collections.Counter)
for run,ops in per.items():
    g=runs[run][:2]
    for i,(t,o) in enumerate(ops):
        e=o.get('ess_text') or ''
        if len(e)<20: continue
        lines=[l.strip() for l in e.split('\n') if len(l.strip())>=12]
        if not lines: continue
        later=' '.join((o2.get('oldtext') or '') for t2,o2 in ops[i+1:] if o2.get('kind')=='pair')
        # whole rewrites of the same file later also supersede
        sup=sum(1 for l in lines if l in later)
        frac=sup/len(lines)
        agg[g]['ess']+=len(e); agg[g]['sup']+=len(e)*frac; agg[g]['ops']+=1; agg[g]['ops_sup']+=frac>0.5
for g in sorted(agg):
    A=agg[g]; print(g,'ops',A['ops'],'ess chars',A['ess'],'superseded-by-later-edit chars %.0f (%.0f%%), ops >50%% superseded %d'%(A['sup'],100*A['sup']/A['ess'],A['ops_sup']))
