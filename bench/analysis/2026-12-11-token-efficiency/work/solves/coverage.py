# per run, per task data file: fraction of the file's distinctive lines that appear in any tool result the model saw
import sqlite3,os,json,re,collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
TASKS='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/cache/shellbench/tasks/'
TXT={'txt','eml','html','csv','json','log','md','ics','vcf','patch','py','ts','yaml','yml','xml','toml','htm','sh'}
db=sqlite3.connect(DB,uri=True)
def norm(s): return re.sub(r'\s+',' ',s).strip()
out={}
for task in sorted(os.listdir(TASKS)):
  root=TASKS+task+'/environment/data'
  files={}
  for dp,ds,fs in os.walk(root):
    for f in fs:
      p=os.path.join(dp,f); rel=os.path.relpath(p,root).replace(chr(92),'/')
      ext=f.rsplit('.',1)[-1].lower()
      if ext in TXT and os.path.getsize(p)<400000:
        try: files[rel]=open(p,encoding='utf-8',errors='replace').read()
        except: pass
      else: files[rel]=None
  cnt=collections.Counter()
  flines={}
  for rel,t in files.items():
    if t is None: continue
    ls=set(norm(l) for l in t.split('\n'))
    ls={l for l in ls if len(l)>=24}
    flines[rel]=ls; cnt.update(ls)
  dist={rel:[l for l in ls if cnt[l]==1] for rel,ls in flines.items()}
  for id,m,a,rep,s in db.execute("select id,model,arm,rep,status from runs where task=? and exp not like '%direct'",(task,)):
    res=norm('\n'.join((r or '') for (r,) in db.execute("select result from calls where run=?",(id,))))
    cmds='\n'.join((c or '')+' '+(j or '') for c,j in db.execute("select cmd,args_json from calls where run=?",(id,)))
    cov={}
    for rel in files:
      base=rel.split('/')[-1]
      named_cmd = base in cmds or base.replace(' ',chr(92)+' ') in cmds
      named_res = base in res
      d=dist.get(rel)
      if d: 
        seen=sum(1 for l in d if l in res); frac=seen/len(d)
      else: frac=None
      cov[rel]=(round(frac,3) if frac is not None else None, named_cmd, named_res, len(d) if d else 0)
    out[id]=dict(task=task,model=m,arm=a,rep=rep,status=s,cov=cov)
json.dump(out,open('coverage.json','w'))
print(len(out))
