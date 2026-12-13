# Lazy results: the model gets a handle, not the text, and must ask again for it.
# Bound: results with no verbatim use (K-char shingle) in ANY later model output save their full cost;
# every used result costs one extra turn (the fetch).
import sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=int(sys.argv[1]) if len(sys.argv)>1 else 24
TURN={'opus':0.0050,'sonnet':0.0019}; CPT={'swe-rebench':2.6,'shellbench':2.25}
def norm(s): return re.sub(r'\s+',' ',s)
def sh(s): return {hash(s[i:i+K]) for i in range(0,max(0,len(s)-K+1))}
c=con(); agg=collections.defaultdict(collections.Counter)
for rid,model,src,task,st,cost,nt in runs(c):
    p=P[model]; T=turns(c,rid); C=calls(c,rid); n=len(T)
    th={r[0]:(r[1] or '') for r in c.execute("select idx,thinking from turns where run=?",(rid,))}
    args=collections.defaultdict(str)
    for cl in C: args[cl[0]]+='\n'+(cl[3] or '')
    outsh=[sh(norm((T[j][14] or '')+'\n'+th.get(j,'')+'\n'+args[j])) for j in range(n)]
    g=agg[(model,src)]; g['cost']+=cost
    for (turn,idx,tool,cmd,aj,ac,res,rc) in C:
        if not res or rc<200: continue
        tok=rc/CPT[src]; L=max(0,n-turn-2); normal=tok*(p['w']+p['r']*L)/1e6
        R=sh(norm(res)); used=any(R & outsh[j] for j in range(turn+1,n))
        g['n']+=1; g['normal']+=normal
        if used: g['used']+=1; g['pen']+=TURN[model]
        else: g['unused_cost']+=normal
for k in sorted(agg):
    g=agg[k]; C=g['cost']
    print(k,'K',K,'results>=200ch n',g['n'],'used',g['used'],'unused cost %.1f%%  fetch penalty %.1f%%  net %+.1f%%'%(100*g['unused_cost']/C,100*g['pen']/C,100*(g['unused_cost']-g['pen'])/C))
