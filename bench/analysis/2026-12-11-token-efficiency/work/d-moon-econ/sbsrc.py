# For ShellBench new-file heredocs (deliverables): which earlier result each >=K-char verbatim span comes from,
# by the source command's category; priced at output + write-back + reads.
import sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=int(sys.argv[1]) if len(sys.argv)>1 else 40
CPT=2.47
sys.argv=[sys.argv[0],'24']
src_txt=open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/eph_common.py').read()
cat_def=src_txt[src_txt.index('def cat'):src_txt.index('c=con()')]
exec(cat_def)
def norm(s): return re.sub(r'[ \t]+',' ',s)
c=con()
agg=collections.defaultdict(lambda: collections.Counter())
for rid,model,src,task,st,cost,nt in runs(c,sources=('shellbench','swe-rebench')):
    p=P[model]; C=calls(c,rid); n=len(turns(c,rid)); g=agg[(model,src)]; g['cost']+=cost
    pools=[]  # (category, shingle set)
    byturn=collections.defaultdict(list)
    for cl in C: byturn[cl[0]].append(cl)
    for t in sorted(byturn):
        for (turn,idx,tool,cmd,aj,ac,res,rc) in byturn[t]:
            if re.search(r'cat\s*>{1,2}\s*\S+\s*<<|tee\s+\S+\s*<<',cmd or ''):
                s=norm(cmd); cov={}
                for i in range(len(s)-K+1):
                    h=hash(s[i:i+K])
                    for cg,S in pools:
                        if h in S:
                            for j in range(i,i+K): cov.setdefault(j,cg)
                            break
                later=n-t-1
                unit=(p['out']+(p['w'] if later>=1 else 0)+p['r']*max(0,later-1))/1e6/CPT
                g['heredoc']+=len(s)*unit
                for j,cg in cov.items(): g['from '+cg]+=unit
        for (turn,idx,tool,cmd,aj,ac,res,rc) in byturn[t]:
            r=norm(res or ''); pools.append((cat(cmd),{hash(r[i:i+K]) for i in range(len(r)-K+1)}))
for key in sorted(agg):
    g=agg[key]; C=g['cost']
    print(key,'K',K,'heredoc new files %.1f%%'%(100*g['heredoc']/C),' '.join('%s %.2f%%'%(k,100*v/C) for k,v in sorted(g.items()) if k.startswith('from')))
