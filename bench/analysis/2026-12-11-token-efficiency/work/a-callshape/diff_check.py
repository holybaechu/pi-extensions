# git diff results in coding runs: cost and how much restates text the session itself wrote ('+' lines seen in earlier call args).
import sqlite3,json,collections,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
CPT={'swe-rebench':2.6,'shellbench':2.25}
nt={r:n for r,n in c.execute("select run,count(*) from turns group by run")}
out=collections.defaultdict(collections.Counter)
for run,model,src,arm,rc in c.execute("select id,model,source,arm,cost from runs where source!='automationbench' and exp not like '%direct' and arm in ('candidate','default')"):
    po,pw,pr=PR[model]; k=(model,src,arm); out[k]['cost']+=rc; out[k]['runs']+=1
    seen=set()
    for turn,tool,a,res in c.execute("select turn,tool,args_json,result from calls where run=? order by turn,idx",(run,)):
        if res and re.search(r'^diff --git',res,re.M) and 'git diff' in a:
            later=max(nt[run]-turn-1,0)
            unit=(pw+pr*later)/CPT[src]
            out[k]['n']+=1; out[k]['$diff']+=len(res)*unit
            if later<=1: out[k]['last2']+=1
            rest=sum(len(l) for l in res.split('\n') if l.startswith('+') and not l.startswith('+++') and len(l.strip())>3 and l[1:].strip() in seen)
            out[k]['$restated']+=rest*unit
        try: d=json.loads(a)
        except: d={}
        for v in d.values():
            if isinstance(v,str):
                for l in v.split('\n'):
                    if len(l.strip())>3: seen.add(l.strip())
for k in sorted(out):
    o=out[k]
    if o['n']: print(k,'runs',o['runs'],'diff calls',o['n'],'in last 2 turns',o['last2'],'diff %% %.2f restated %% %.2f'%(100*o['$diff']/o['cost'],100*o['$restated']/o['cost']))
