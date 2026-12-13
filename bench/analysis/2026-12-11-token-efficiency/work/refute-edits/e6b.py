import sys,pickle; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/refute-edits')
from common import *
G=collections.defaultdict(collections.Counter)
for run,turn,tool,cmd,aj,res,rc in db.execute("select run,turn,tool,cmd,args_json,result,result_chars from calls"):
    if run not in RUNS: continue
    R=RUNS[run]; g=(R['model'],R['source'],R['arm']); T=NT[run]; o,cw,cr=P[R['model']]
    s=cmd or aj
    if re.search(r"git (--no-pager )?diff(?! --stat)(?! --name)",s) and 'git diff --quiet' not in s:
        # estimate diff part of result: lines starting with diff --git/@@/+/-/space after first 'diff --git'
        k=(res or '').find('diff --git')
        dchars=len(res)-k if k>=0 else 0
        G[g]['n']+=1; G[g]['$']+=dchars/2.4*((1 if turn<T-1 else 0)*cw+max(0,T-turn-2)*cr)/1e6
for g in sorted(G):
    if g[1]=='swe-rebench': print(g,'git diff calls',G[g]['n'],'diff-result carry $%.3f = %.2f%% of arm'%(G[g]['$'],100*G[g]['$']/ARM[g]))
