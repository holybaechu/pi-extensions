import pickle, statistics as st, re, sys, random
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/turns')
from cls import db
from collections import defaultdict, Counter
runs, T = pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
c=db(); prompt={r:t for r,t in c.execute("select run,text from system where section='user'")}
LOOK={'nav','search','read','read+search','convert','py','git'}
PATH=re.compile(r"[A-Za-z0-9_.\-/]*[A-Za-z0-9_\-]+\.[A-Za-z]{1,6}\b|(?:/[A-Za-z0-9_.\-]+){2,}")
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_]{5,}")
STOP=set('python3 head tail grep sed cat find echo dev null sort uniq import print open read lines include exclude node_modules utf-8 encoding errors replace'.split())
def keys(cmd):
    cmd=re.sub(r"/tmp/\S+","",cmd)
    ks=set(p.split('/')[-1] for p in PATH.findall(cmd) if not p.startswith('/dev') and len(p.split('/')[-1])>3)
    # identifiers inside quotes (grep patterns)
    for q in re.findall(r"'([^']{1,200})'|\"([^\"]{1,200})\"", cmd):
        s=q[0] or q[1]
        ks|=set(w for w in IDENT.findall(s) if w.lower() not in STOP)
    return ks
def classify_run(r):
    ts=T[r['id']]; out=[]; hist=[prompt.get(r['id'],'')]
    for i,t in enumerate(ts):
        ctx='\n'.join(hist[:-1]) if i>0 else hist[0]   # excludes previous turn's results
        cmd='\n'.join(x['cmd'] for x in t['calls'])
        if i>0 and t['prim'] in LOOK and ts[i-1]['calls']:
            prev=ts[i-1]; pres='\n'.join(x['res'] for x in prev['calls']); pcmd='\n'.join(x['cmd'] for x in prev['calls'])
            ks=keys(cmd)
            before=ctx
            if not ks: lab='nokeys'
            elif all(k in before for k in ks): lab='indep'
            elif any(k in pres and k not in before for k in ks): lab='dep'
            else: lab='novel'   # keys not seen anywhere: guessed names
            out.append((i,lab,ks))
        hist.append(cmd); hist.append('\n'.join(x['res'] for x in t['calls']))
    return out
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
P={'opus':(0.2e-6,20e-6,5e-6),'sonnet':(0.1e-6,10e-6,2.5e-6)}; WO={'opus':85,'sonnet':85}
samples=[]
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        cnt=Counter(); val=0
        for r in rs:
            for i,lab,ks in classify_run(r):
                cnt[lab]+=1
                if lab=='indep':
                    t=T[r['id']][i]; pr=P[model]; val+=t['cread']*pr[0]+70*pr[1]+WO[model]*pr[2]
                    if arm=='candidate': samples.append((model,src,r['id'],i,ks))
        n=len(rs); cost=st.mean(r['cost'] for r in rs); tot=sum(cnt.values())
        print(f'{model} {src:11} {arm:9} look-turns after a call/run {tot/n:5.2f}: indep {cnt["indep"]/n:.2f} dep {cnt["dep"]/n:.2f} novel {cnt["novel"]/n:.2f} nokeys {cnt["nokeys"]/n:.2f} | merge-value of indep turns ${val/n:.4f}/run = {100*val/n/cost:.1f}%')
random.seed(3)
pickle.dump(samples,open('D:/Projects/epsilon/.audit/edge3/work/turns/indep_samples.pkl','wb'))
