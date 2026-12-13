import pickle, statistics as st, re
from collections import Counter, defaultdict
runs,T=pickle.load(open('D:/Projects/epsilon/.audit/edge3/work/turns/data.pkl','rb'))
P={'opus':(0.2e-6,20e-6,5e-6),'sonnet':(0.1e-6,10e-6,2.5e-6)}
LOOK={'nav','search','read','read+search','convert','py','git'}
FILE=re.compile(r"[A-Za-z0-9_.\-/]*[A-Za-z0-9_\-]+\.[A-Za-z]{1,6}\b")
def files(cmd): return set(f.split('/')[-1] for f in FILE.findall(re.sub(r'/tmp/\S+','',cmd)) if len(f.split('/')[-1])>4 and not re.match(r'^\d',f.split('/')[-1]))
def readranges(cmd): return re.findall(r"sed -n '?(\d+),(\d+)p'?\s+(\S+)", cmd)
def norm(c): return re.sub(r'\s+',' ',re.sub(r'\| *(tail|head|grep)[^|;&]*','',c)).strip()
E1=[r for r in runs.values() if 'direct' not in r['exp'] and r['source']!='automationbench']
ex=defaultdict(list)
for model in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench'):
    for arm in ('candidate','default','codemode'):
        rs=[r for r in E1 if r['model']==model and r['source']==src and r['arm']==arm]
        c=Counter(); v=Counter()
        for r in rs:
            ts=T[r['id']]; tests=[]
            for i in range(1,len(ts)):
                p,t=ts[i-1],ts[i]
                if not t['calls'] or not p['calls']: continue
                pc='\n'.join(x['cmd'] for x in p['calls']); tc='\n'.join(x['cmd'] for x in t['calls']); pr='\n'.join(x['res'] for x in p['calls'])
                val=t['cread']*P[model][0]+70*P[model][1]+85*P[model][2]
                lab=None
                if p['prim'] in LOOK and t['prim'] in LOOK:
                    pf=files(pc); tf=files(tc)
                    rr_p={x[2].split('/')[-1] for x in readranges(pc)}; rr_t={x[2].split('/')[-1] for x in readranges(tc)}
                    if rr_t and rr_t & rr_p: lab='look>same-file range again'
                    elif tf and tf <= pf: lab='look>same files'
                    elif tf and any(f in pr and f not in pc for f in tf): lab='look>file named in prev output'
                    else: lab='look>other look'
                elif p['prim'] in ('edit',) and t['prim'] in LOOK:
                    lab='edit>look edited file' if files(pc)&files(tc) else 'edit>look other'
                elif p['prim'] in ('edit','edit+test') and t['prim']=='test':
                    lab='edit>test(repeat cmd)' if any(norm(x)==norm(tc) for x in tests) else 'edit>test(new cmd)'
                elif p['prim'] in ('test','edit+test') and t['prim']=='test':
                    lab='test>test(reads prev log)' if re.search(r'/tmp/\S+\.(log|txt|out)',pc) and re.findall(r'/tmp/\S+\.(?:log|txt|out)',pc)[0] in tc else 'test>test'
                elif p['prim']=='test' and t['prim'] in ('edit','edit+test'): lab='test>edit'
                elif p['prim'] in LOOK and t['prim'] in ('edit','edit+test'): lab='look>edit'
                elif p['prim'] in ('edit','edit+test') and t['prim'] in ('edit','edit+test'): lab='edit>edit'
                else: lab='other'
                c[lab]+=1; v[lab]+=val
                if arm=='candidate' and model=='opus': ex[lab].append((r['id'],i))
                if t['prim'] in ('test','edit+test'): tests.append(tc)
        n=len(rs); cost=st.mean(r['cost'] for r in rs)
        print(f'### {model} {src} {arm} (n={n}, ${cost:.3f})')
        for k,x in sorted(c.items(), key=lambda kv:-kv[1]):
            print(f'    {k:30} {x/n:5.2f}/run  merge-value ${v[k]/n:.4f}/run {100*v[k]/n/cost:4.1f}%')
pickle.dump(ex,open('D:/Projects/epsilon/.audit/edge3/work/turns/pair_examples.pkl','wb'))
