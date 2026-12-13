import sqlite3,re,collections,json
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
pathre=re.compile(r'^(\./|/app/)')
def cls(tool,cmd,args,res):
    s=(cmd or '')+' '+(args or '')
    if tool in('write','edit'): return 'write'
    if '/tmp/pi-bash' in s: return 'savedlog'
    if re.search(r"(cat|tee)\s*>+\s*\S*output|> ?/app/output|open\([^)]*output[^)]*['\"]w|writeFile|tools\.write",s): return 'write'
    ls=(res or '').split('\n')
    if sum(1 for l in ls if pathre.match(l))>0.6*len(ls) and len(ls)>10: return 'listing'
    if re.search(r'(cat|head|wc|ls)\s+[^|]*output',s) and len(s)<200: return 'verify'
    return 'read'
for model in ['opus','sonnet']:
  for arm in ['candidate','default','codemode']:
    runs=[r[0] for r in c.execute("select id from runs where model=? and source='shellbench' and arm=? and exp not like '%direct'",(model,arm))]
    cnt=collections.Counter(); ch=collections.Counter()
    for rid in runs:
      for tool,cmd,args,res,rc in c.execute("select tool,cmd,args_json,result,result_chars from calls where run=?",(rid,)):
        k=cls(tool,cmd,args,res); cnt[k]+=1; ch[k]+=rc or 0
    n=len(runs)
    print(model,arm,' '.join(f"{k}:{cnt[k]/n:.2f}@{ch[k]/max(cnt[k],1)/1000:.1f}k" for k in ['listing','read','savedlog','write','verify']))
