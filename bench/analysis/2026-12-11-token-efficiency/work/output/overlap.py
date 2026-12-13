# Restated text in edits: for each (old,new) replacement pair, chars of new that repeat old (common prefix + common suffix).
import sqlite3,re,collections,json,ast,sys
sys.path.insert(0,'.')
from args import HD, db, P
def pairs_py(body):
    out=[]
    try: tree=ast.parse(body)
    except Exception: return out
    env={}
    for node in ast.walk(tree):
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            env[node.targets[0].id]=node.value.value
    def val(n):
        if isinstance(n,ast.Constant) and isinstance(n.value,str): return n.value
        if isinstance(n,ast.Name): return env.get(n.id)
        if isinstance(n,ast.BinOp) and isinstance(n.op,ast.Add):
            a,b=val(n.left),val(n.right); return a+b if a is not None and b is not None else None
        return None
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='replace' and len(node.args)>=2:
            o,n=val(node.args[0]),val(node.args[1])
            if o is not None and n is not None: out.append((o,n))
    return out
def ov(o,n):
    p=0
    while p<min(len(o),len(n)) and o[p]==n[p]: p+=1
    s=0
    while s<min(len(o),len(n))-p and o[-1-s]==n[-1-s]: s+=1
    return p+s
agg=collections.defaultdict(collections.Counter);costs=collections.Counter()
for rid,model,arm,src,cost in db.execute("select id,model,arm,source,cost from runs where exp not like '%direct' and source!='automationbench'"):
    costs[(model,src,arm)]+=cost
    for tool,aj in db.execute("select tool,args_json from calls where run=?",(rid,)):
        a=json.loads(aj);prs=[]
        if tool=='bash':
            for m in HD.finditer(a.get('command','')):
                if 'replace' in m.group(4): prs+=pairs_py(m.group(4))
        elif tool=='edit':
            prs=[(e.get('oldText',''),e.get('newText','')) for e in a.get('edits') or []]
        elif tool=='codemode':
            for m in re.finditer(r"oldText\s*:\s*(`(?:\\.|[^`\\])*`)\s*,\s*newText\s*:\s*(`(?:\\.|[^`\\])*`)",a.get('code',''),re.S):
                prs.append((m.group(1)[1:-1],m.group(2)[1:-1]))
        c=agg[(model,src,arm)]
        for o,n in prs:
            c['ops']+=1;c['old']+=len(o);c['new']+=len(n);c['restated']+=ov(o,n)
for k in sorted(agg):
    a=agg[k]
    if not a['ops']: continue
    m=P[k[0]]*0.41*1.35
    print(*k,'ops',a['ops'],'old %d new %d restated-in-new %d (%.0f%% of new); old+restated = %.2f%% of cost'%(a['old'],a['new'],a['restated'],100*a['restated']/max(1,a['new']),100*(a['old']+a['restated'])*m/costs[k]))
