import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
CPT=2.4
agg=collections.defaultdict(collections.Counter)
EDIT={}
for run,turn,idx,tool,cmd,aj,ac in db.execute("select run,turn,idx,tool,cmd,args_json,arg_chars from calls"):
    if run not in RUNS: continue
    R=RUNS[run]; g=(R['model'],R['source'],R['arm'])
    try: a=json.loads(aj)
    except: a={}
    m=classify(tool,a,cmd)
    if not m: continue
    T=NT[run]; o,cw,cr=P[R['model']]
    tok=ac/CPT
    later=max(0,T-turn-2); hn=1 if turn<T-1 else 0
    agg[g]['calls']+=1; agg[g]['chars']+=ac
    agg[g]['out']+=tok*o/1e6; agg[g]['all']+=tok*(o+hn*cw+later*cr)/1e6
    key=sorted(m)[0] if len(m)==1 else '+'.join(sorted(m))
    agg[g]['n:'+key]+=1; agg[g]['$:'+key]+=tok*(o+hn*cw+later*cr)/1e6
    EDIT[(run,turn,idx)]=m
for g in sorted(agg):
    A=agg[g]; n=NR[g]
    print(g,'runs',n,'calls',A['calls'],'chars',A['chars'],'out %.1f%% all %.1f%% $/run %.4f'%(100*A['out']/ARM[g],100*A['all']/ARM[g],A['all']/n))
    print('   ',', '.join('%s %d %.1f%%'%(k[2:],A[k],100*A['$:'+k[2:]]/ARM[g]) for k in sorted(A,key=lambda k:-A.get('$:'+k[2:],0)) if k.startswith('n:')))
import pickle; pickle.dump(EDIT,open('edit_calls.pkl','wb'))
