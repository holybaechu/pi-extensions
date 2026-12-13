import sys,pickle,ast,difflib; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
CPT=2.4
def pyblocks(s):
    for m in re.finditer(r"python3?\s+-\s*<<-?\s*['\"]?(\w+)['\"]?[^\n]*\n(.*?)\n\1\b",s,re.S): yield m.group(2)
def pairs_from_py(src):
    try: t=ast.parse(src)
    except Exception: return None
    env={}
    out=[]
    for node in ast.walk(t):
        if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) and isinstance(node.value.value,str):
            for tg in node.targets:
                if isinstance(tg,ast.Name): env[tg.id]=node.value.value
    def val(n):
        if isinstance(n,ast.Constant) and isinstance(n.value,str): return n.value
        if isinstance(n,ast.Name): return env.get(n.id)
    for node in ast.walk(t):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='replace' and len(node.args)>=2:
            a,b=val(node.args[0]),val(node.args[1])
            if a is not None and b is not None: out.append((a,b))
    return out
G=collections.defaultdict(collections.Counter)
for run,turn,idx,tool,cmd,aj,ac in db.execute("select run,turn,idx,tool,cmd,args_json,arg_chars from calls"):
    if (run,turn,idx) not in EDIT: continue
    R=RUNS[run]; g=(R['model'],R['source'],R['arm']); T=NT[run]; o,cw,cr=P[R['model']]
    mult=(o+(1 if turn<T-1 else 0)*cw+max(0,T-turn-2)*cr)/1e6/CPT
    a=json.loads(aj); prs=[]
    if tool=='edit':
        for e in a.get('edits') or [a]: prs.append((e.get('oldText',''),e.get('newText','')))
    elif tool=='bash':
        for src in pyblocks(cmd or ''):
            p=pairs_from_py(src)
            if p: prs+=p
    for old,new in prs:
        ol=old.split('\n'); nl=new.split('\n')
        sm=difflib.SequenceMatcher(None,ol,nl,autojunk=False)
        same=sum(sum(len(x)+1 for x in ol[i1:i2]) for tag,i1,i2,j1,j2 in sm.get_opcodes() if tag=='equal')
        hunks=sum(1 for op in sm.get_opcodes() if op[0]!='equal') or 1
        deleted=sum(sum(len(x)+1 for x in ol[i1:i2]) for tag,i1,i2,j1,j2 in sm.get_opcodes() if tag in('delete','replace'))
        G[g]['pairs']+=1; G[g]['old']+=len(old); G[g]['new']+=len(new); G[g]['same_in_new']+=same
        G[g]['$old_ctx']+=same*mult; G[g]['$copy']+=same*mult; G[g]['$deleted']+=deleted*mult
        G[g]['$save']+=max(0,len(old)+same-25*hunks)*mult
    G[g]['editchars']+=ac
for g in sorted(G):
    if g[2]=='codemode': continue
    A=G[g]; c=ARM[g]
    print(g,'pairs',A['pairs'],'old',A['old'],'new',A['new'],'ctx',A['same_in_new'],'oldctx/editchars %.1f%%'%(100*2*A['same_in_new']/A['editchars']),'(old+new ctx) %.2f%% deleted %.2f%% line-edit gross %.2f%%'%(100*2*A['$copy']/c,100*A['$deleted']/c,100*A['$save']/c))
