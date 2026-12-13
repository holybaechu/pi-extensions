import sqlite3,json,collections,re,ast
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
hd=re.compile(r"python3?\s+-\s*<<\s*'?(\w+)'?\n(.*?)\n\1\b",re.S)
def pairs_py(code):
  out=[]
  try: tree=ast.parse(code)
  except SyntaxError: return None
  names={}
  for n in ast.walk(tree):
    if isinstance(n,ast.Assign) and isinstance(n.value,ast.Constant) and isinstance(n.value.value,str):
      for t in n.targets:
        if isinstance(t,ast.Name): names[t.id]=n.value.value
  def val(a):
    if isinstance(a,ast.Constant) and isinstance(a.value,str): return a.value
    if isinstance(a,ast.Name): return names.get(a.id)
  for n in ast.walk(tree):
    if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='replace' and len(n.args)>=2:
      o,w=val(n.args[0]),val(n.args[1])
      if o is not None and w is not None: out.append((o,w))
  return out
def restated(o,w):
  i=0
  while i<min(len(o),len(w)) and o[i]==w[i]: i+=1
  j=0
  while j<min(len(o),len(w))-i and o[-1-j]==w[-1-j]: j+=1
  return i+j
js=re.compile(r"""oldText\s*:\s*(`[^`]*`|'[^']*'|"[^"]*")\s*,\s*newText\s*:\s*(`[^`]*`|'[^']*'|"[^"]*")""",re.S)
for m in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source=?",(m,arm,src)).fetchall()
    cost=sum(c for _,c in runs);ops=0;old=0;rest=0;new=0;unparsed=0
    for rid,_ in runs:
      for tool,cmd,aj in db.execute("select tool,cmd,args_json from calls where run=?",(rid,)):
        prs=[]
        if tool=='edit':
          try: prs=[(e['oldText'],e['newText']) for e in json.loads(aj).get('edits',[])]
          except Exception: unparsed+=1
        elif tool=='bash' or tool=='codemode':
          c=cmd or ''
          if tool=='codemode':
            prs=[(a[1:-1],b[1:-1]) for a,b in js.findall(c)]
          for mm in hd.finditer(c):
            p=pairs_py(mm.group(2))
            if p is None: unparsed+=1
            else: prs+=p
        for o,w in prs:
          ops+=1;old+=len(o);new+=len(w);rest+=restated(o,w)
    n=len(runs);f=0.41*P[m]*1.3/cost  # 1.3 ~ context multiplier guess
    print(m,src,arm,'ops',ops,'old %d new %d restated %d (%.0f%% of new) -> old+rest %.2f%% of cost (x1.3 ctx); unparsed heredocs %d'%(old,new,rest,100*rest/max(new,1),100*(old+rest)*f,unparsed))
