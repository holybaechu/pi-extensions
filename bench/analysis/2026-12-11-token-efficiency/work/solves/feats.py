# per-run features for E1 coding runs -> feats.json
import sqlite3,json,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
cv=json.load(open('coverage.json'))
TEST=re.compile(r'\b(pytest|mvn\b[^\n]*\btest|gradle[^\n]*test|go test|cargo test|npm (run )?test|npx (vitest|jest)|vitest|jest|yarn test|pnpm (run )?test|python3? -m (pytest|unittest)|make test|\./mvnw[^\n]*test)')
WRITE=re.compile(r"(cat\s*>|>\s*[\w./~-]+\s*<<|tee\s|sed -i|perl -pi|open\([^)]*['\"]w['\"]|write_text|writeFileSync|tools\.(write|edit)\(|\bapply_patch|git apply|patch -p|>>?\s*/?[\w./-]*output/)")
CUT=re.compile(r'\[\.\.\. [^\]]*omitted\. Full output|\[Showing [^\]]*Full output')
feats={}
for id,m,a,t,src,rep,s,cost,turns,calls,rc,th,tout in db.execute("select id,model,arm,task,source,rep,status,cost,turns,n_calls,result_chars,thinking_chars,t_output from runs where exp not like '%direct' and source!='automationbench'"):
  cl=db.execute("select turn,idx,tool,cmd,args_json,result,is_error from calls where run=? order by turn,idx",(id,)).fetchall()
  def text(c): return (c[3] or '')+'\n'+(c[4] or '')
  writes=[i for i,c in enumerate(cl) if c[2] in('write','edit') or WRITE.search(text(c))]
  tests=[i for i,c in enumerate(cl) if TEST.search(text(c))]
  lw=writes[-1] if writes else -1
  after=cl[lw+1:] if lw>=0 else []
  test_after=any(TEST.search(text(c)) for c in cl[max(lw,0):]) if lw>=0 else False
  reread_out=any(re.search(r'(cat|head|wc|less|json\.tool|jq|python3?)[^\n|;]*output/',text(c).split('EOF')[-1]) for c in cl[max(lw,0):]) if (src=='shellbench' and lw>=0) else False
  n_cut=sum(1 for c in cl if c[5] and CUT.search(c[5]))
  n_err=sum(1 for c in cl if c[6])
  f=dict(id=id,model=m,arm=a,task=t,src=src,rep=rep,solved=s=='solved',cost=cost,turns=turns,calls=calls,result_chars=rc,thinking=th,out_tok=tout,
         n_write=len(writes),n_test=len(tests),test_after_last_write=test_after,reread_out=reread_out,calls_after_last_write=len(after),n_cut=n_cut,n_err=n_err)
  if src=='shellbench' and str(id) in cv:
    cov=cv[str(id)]['cov']
    f['files_seen']=sum(1 for v in cov.values() if v[0] is not None and v[3]>=1 and v[0]>=0.5)
    f['files_named']=sum(1 for v in cov.values() if v[1] or v[2])
  feats[id]=f
json.dump(feats,open('feats.json','w'))
# within-cell comparison: cells (task,model) mixed; pooled over arms
import collections,statistics
cells=collections.defaultdict(list)
for f in feats.values(): cells[(f['task'],f['model'])].append(f)
for model in ('opus','sonnet'):
 for src in ('swe-rebench','shellbench'):
  keys=['cost','turns','calls','result_chars','thinking','out_tok','n_test','n_cut','n_err','calls_after_last_write']+(['files_seen','files_named'] if src=='shellbench' else [])
  agg=collections.defaultdict(list); bools=collections.defaultdict(lambda:[0,0,0,0]); ncell=0
  for (t,mm),fs in cells.items():
    if mm!=model or fs[0]['src']!=src: continue
    S=[f for f in fs if f['solved']]; U=[f for f in fs if not f['solved']]
    if not S or not U: continue
    ncell+=1
    for k in keys:
      ms=statistics.mean(f[k] for f in S); mu=statistics.mean(f[k] for f in U); base=statistics.mean(f[k] for f in fs) or 1
      agg[k].append((ms-mu)/base)
    for k in (['test_after_last_write'] if src=='swe-rebench' else ['reread_out']):
      bools[k][0]+=sum(f[k] for f in S); bools[k][1]+=len(S); bools[k][2]+=sum(f[k] for f in U); bools[k][3]+=len(U)
  print(f"== {model} {src}: {ncell} mixed cells")
  for k,v in agg.items():
    pos=sum(1 for x in v if x>0); neg=sum(1 for x in v if x<0)
    print(f"  {k:24s} mean rel diff (S-U)/cellmean {statistics.mean(v):+.2f}  cells S>U {pos} S<U {neg}")
  for k,v in bools.items(): print(f"  {k}: solved {v[0]}/{v[1]}  unsolved {v[2]}/{v[3]}")
