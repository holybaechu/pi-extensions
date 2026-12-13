# "Shown once" results: the newest tool result is sent uncached (breakpoint moved to the end of the
# assistant message before it) and replaced by a stub from the next request on. Oracle and rule sizing.
import sys, json
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
K=int(sys.argv[1]) if len(sys.argv)>1 else 24
STUB=30  # tokens of a stub like "[output of `pytest -q tests/x` shown once; full text: /tmp/sm/out-12.txt]"
CPT={'swe-rebench':2.6,'shellbench':2.25}
def norm(s): return re.sub(r'\s+',' ',s)
def sh(s): return {hash(s[i:i+K]) for i in range(0,max(0,len(s)-K+1),1)}
def cat(cmd):
    x=re.sub(r"<<\s*'?(\w+)'?.*?\n\1\b",'',cmd or '',flags=re.S)
    x=re.sub(r'^\s*cd\s+\S+\s*(&&|;)\s*','',x)
    if re.search(r'\b(pytest|go test|mvn|gradle|cargo test|npx vitest|npm test|jest|tox|make test|unittest|cargo build|go build|tsc|mvnw)\b',x): return 'test/build'
    if re.search(r'^\s*(git\s+(diff|status|log|show|stash))',x): return 'git'
    if re.search(r'^\s*(cat\s*>|tee\s|python3?\s+-\s*<<|sed\s+-i|perl\s+-[pi])',cmd or '') : return 'write/edit'
    if re.search(r'^\s*(grep|rg|find|ls|tree|wc|du)\b',x): return 'search/list'
    if re.search(r'^\s*(cat|sed\s+-n|head|tail|nl|awk|less|strings|pdftotext|unzip -p|xxd|file)\b',x): return 'view'
    if re.search(r'^\s*python3?\b',x): return 'python-run'
    return 'other'
c=con()
agg=collections.defaultdict(lambda: collections.defaultdict(float))
samples=[]
for rid,model,src,task,st,cost,nt in runs(c):
    p=P[model]; T=turns(c,rid); C=calls(c,rid); n=len(T)
    outs=[]
    for t in T: outs.append(t[14] or '')
    th={r[0]:(r[1] or '') for r in c.execute("select idx,thinking from turns where run=?",(rid,))}
    args=collections.defaultdict(str)
    for cl in C: args[cl[0]]+='\n'+(cl[3] or cl[4] or '')
    outsh=[sh(norm(outs[j]+'\n'+th.get(j,'')+'\n'+args[j])) for j in range(n)]
    g=agg[(model,src)]; g['cost']+=cost; g['runs']+=1
    for (turn,idx,tool,cmd,aj,ac,res,rc) in C:
        if not res: continue
        tok=rc/CPT[src]
        k=turn; later_reads=max(0,n-k-2)
        normal=tok*(p['w']+p['r']*later_reads)/1e6
        eph=tok*p['i']/1e6 + STUB*(p['w']+p['r']*max(0,later_reads-1))/1e6
        save=normal-eph
        R=sh(norm(res))
        # a late use counts only if the shared text is not already in the model's own output from turn k+1 on
        own=set(outsh[k+1]) if k+1<n else set()
        late=[]
        for j in range(k+2,n):
            hit=(R & outsh[j]) - own
            if hit: late.append(j)
            own|=outsh[j]
        cg=cat(cmd); big=rc>=2000
        g['res_cost']+=normal
        for key in ('all',cg):
            g[key+' n']+=1; g[key+' save']+=save; g[key+' late_n']+= 1 if late else 0
            if not late: g[key+' oracle']+=save
            if big: g[key+' bign']+=1; g[key+' bigsave']+=save; g[key+' biglate']+=1 if late else 0
        samples.append((rid,model,src,turn,cg,rc,len(late),late[:3],(cmd or '')[:70].replace('\n','|')))
json.dump(samples,open('D:/Projects/epsilon/.audit/edge3/work/d-moon-econ/eph2_samples.json','w'))
for key in sorted(agg):
    g=agg[key]; C=g['cost']
    print(key,'runs',int(g['runs']),'result cost %.1f%%'%(100*g['res_cost']/C),' all-ephemeral gross %.1f%%  oracle(no late verbatim use) %.1f%%'%(100*g['all save']/C,100*g['all oracle']/C))
    for cg in ('test/build','search/list','view','git','python-run','write/edit','other'):
        if g[cg+' n']==0: continue
        print('   %-12s n %4d late-use %3.0f%%  save-if-all %5.2f%%  oracle %5.2f%% | >=2000ch n %3d late %3.0f%% save %5.2f%%'%(cg,g[cg+' n'],100*g[cg+' late_n']/g[cg+' n'],100*g[cg+' save']/C,100*g[cg+' oracle']/C,g[cg+' bign'],100*g[cg+' biglate']/max(1,g[cg+' bign']),100*g[cg+' bigsave']/C))
