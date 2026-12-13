import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
EDIT=pickle.load(open('edit_calls.pkl','rb'))
TP=re.compile(r"(/tests?/|/test_|test_\w+\.py|_test\.go|Test\.java|Tests\.java|\.test\.[jt]sx?|\.spec\.[jt]s|tests\.rs|/src/test/)")
wrote=collections.defaultdict(bool); tchars=collections.Counter(); echars=collections.Counter()
for run,turn,idx,tool,cmd,aj,ac in db.execute("select run,turn,idx,tool,cmd,args_json,arg_chars from calls"):
    if (run,turn,idx) not in EDIT or RUNS[run]['source']!='swe-rebench': continue
    s=cmd or aj
    if tool in('edit','write'): s=json.loads(aj).get('path','')
    echars[run]+=ac
    # target paths: heredoc targets, python p= assignments, tools.write path
    tg=re.findall(r"(?:>>?\s*|p\s*=\s*['\"]|path\s*[:=]\s*['\"]|open\(['\"])([^\s'\"<;&|)]+)",s) if tool not in('edit','write') else [s]
    if any(TP.search(t) for t in tg): wrote[run]=True; tchars[run]+=ac
for model in ('opus','sonnet'):
  for arm in ('candidate','default','codemode',None):
    rs=[k for k,r in RUNS.items() if r['model']==model and r['source']=='swe-rebench' and (arm is None or r['arm']==arm)]
    w=[k for k in rs if wrote[k]]; nw=[k for k in rs if not wrote[k]]
    sv=lambda L:sum(RUNS[k]['status']=='solved' for k in L)
    print(model,arm,'runs',len(rs),'with tests %d solved %d | without %d solved %d | test chars share of edit chars %.0f%%'%(len(w),sv(w),len(nw),sv(nw),100*sum(tchars[k] for k in rs)/max(1,sum(echars[k] for k in rs))))
  # per task split for Sonnet
  if model=='sonnet' or model=='opus':
    bt=collections.defaultdict(lambda:[0,0,0,0])
    for k,r in RUNS.items():
      if r['model']==model and r['source']=='swe-rebench':
        b=bt[r['task'][:22]]; i=0 if wrote[k] else 2; b[i]+=1; b[i+1]+=r['status']=='solved'
    for t,b in sorted(bt.items()): print('   ',t,'tests %d/%d solved, no tests %d/%d'%(b[1],b[0],b[3],b[2]))
