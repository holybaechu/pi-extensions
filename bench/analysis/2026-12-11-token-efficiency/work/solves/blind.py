# Per ShellBench run: data files never named anywhere (cmd or result) and never content-seen = "blind" files; top-level dirs never mentioned.
import sqlite3,json,os,collections,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
cv=json.load(open('coverage.json'))
TASKS='C:/Users/holybaechu/.t3/worktrees/epsilon/t3-1c2a0151-9d2eed2df218e3cc/bench/cache/shellbench/tasks/'
HEADLS=re.compile(r'(find|ls)[^\n|;]*\|\s*head\s+-(n\s*)?\d+')
agg=collections.defaultdict(lambda:[0,0,0,0])
out=[]
for id,v in cv.items():
  task=v['task']
  if not os.path.isdir(TASKS+task+'/environment/data'): continue
  dirs=sorted(os.listdir(TASKS+task+'/environment/data'))
  txt='\n'.join((c or '')+'\n'+(j or '')+'\n'+(r or '') for c,j,r in db.execute("select cmd,args_json,result from calls where run=?",(int(id),)))
  cmds='\n'.join((c or j or '') for c,j in db.execute("select cmd,args_json from calls where run=? order by turn,idx limit 2",(int(id),)))
  unseen=[d for d in dirs if d not in txt]
  blind=sum(1 for f,(fr,nc,nr,nd) in v['cov'].items() if not nc and not nr and not (fr and fr>0))
  headls=bool(HEADLS.search(cmds))
  out.append((v['model'],v['arm'],task[:8],int(id),v['status'],len(unseen),unseen,blind,headls))
  k=(v['model'],'dir_unseen' if unseen else 'all_dirs_seen')
  agg[k][0 if v['status']=='solved' else 1]+=1
  k2=(v['model'],'headls_first2' if headls else 'no_headls')
  agg[k2][0 if v['status']=='solved' else 1]+=1
for k,vv in sorted(agg.items()): print(k,'solved',vv[0],'unsolved',vv[1])
for o in sorted(out):
  if o[5]: print(o[:7])
