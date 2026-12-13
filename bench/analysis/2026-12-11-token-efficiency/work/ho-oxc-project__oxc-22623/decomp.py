import sqlite3,re,statistics as st,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-oxc-project__oxc-22623')
from cls import kind,SRC
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/heldout.db?mode=ro',uri=True)
EXTRA_EDIT=re.compile(r'cat >>? [\w/.]+\.rs|> "?\$\{f%|mv \$f |mv "\$f"|do mv |sed -i')
DEAD={ # run:{turn:category}
70:{4:'cap-reread',11:'env-cfg',13:'env-insta'},
144:{3:'cap-reread',16:'own-filter',17:'env-cfg'},
215:{5:'cap-reread',16:'own-filter',17:'env-cfg',19:'env-insta'},
71:{8:'env-cfg',9:'env-insta'},
142:{4:'codemode-escape',12:'own-filter',13:'env-cfg'},
216:{5:'own-compile',11:'own-compile',12:'env-cfg'},
72:{8:'own-compile',17:'env-cfg'},
143:{14:'env-cfg'},
214:{12:'env-cfg'},
286:{8:'env-cfg'},
360:{0:'env-rg',11:'own-compile'},
431:{0:'env-rg',9:'own-filter',10:'env-cfg'},
287:{},
358:{5:'codemode-escape',6:'codemode-escape',12:'env-cfg'},
432:{4:'codemode-escape',7:'env-cfg'},
288:{5:'pi-placeholder',8:'env-cfg'},
359:{8:'env-cfg'},
430:{5:'env-cfg'},
}
W={'opus':(0.686,0.361,0.339,54.8),'sonnet':(0.652,0.41,0.361,34.8)}
PR={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def analyse(run):
    model,arm,cost,warm,cin=c.execute("select model,arm,cost,c_warm,c_input from runs where id=?",(run,)).fetchone()
    T=c.execute("select idx,output,cache_read,cache_write,c_output,c_read,c_write,thinking_chars,text_chars,call_chars,n_calls,cost from turns where run=? order by idx",(run,)).fetchall()
    calls={}
    for t,tool,cmd in c.execute("select turn,tool,cmd from calls where run=? order by turn,idx",(run,)):
        calls.setdefault(t,[]).append((tool,cmd or ''))
    def lab(t):
        cl=calls.get(t,[])
        if not cl: return 'final'
        ks=[]
        for tool,cmd in cl:
            k=kind(tool,cmd)
            if k!='edit' and EXTRA_EDIT.search(cmd) and not cmd.lstrip().startswith('cd /oxc && git stash'): k='edit'
            if k=='edit' and SRC.search(cmd): k='editS'
            ks.append(k)
        for p in ('editS','edit','test','git','explore'):
            if p in ks: return p
    labels={t[0]:lab(t[0]) for t in T}
    fix=max([t for t,l in labels.items() if l=='editS'] or [0])
    def step(t):
        if t in DEAD.get(run,{}): return 'dead'
        l=labels[t]
        if l=='final': return 'final'
        if l in('editS','edit'): return 'edit'
        if l=='explore': return 'explore'
        return 'verify' if t>fix else 'testbuild'
    pw,pc,pr=PR[model]; w=W[model]
    terms={'args':0,'think':0,'text':0,'cw':0,'cr':0,'prefix':0,'warm':0,'input':cin}
    steps={}
    n=len(T)
    for i,t in enumerate(T):
        idx,out,crd,cwr,co,cr,cw,thc,txc,cac,nc,tc=t
        a=w[1]*cac+w[3]*nc; th=w[0]*thc; tx=w[2]*txc; s=a+th+tx or 1
        terms['args']+=co*a/s; terms['think']+=co*th/s; terms['text']+=co*tx/s
        terms['cr']+=cr
        if i==0: terms['prefix']+=cw
        else: terms['cw']+=cw
        # step attribution: output(t)+read(t)+write(t+1)
        k=step(idx)
        v=co+cr+(T[i+1][6] if i+1<n else 0)
        if i==0: k0='prefix'; steps['prefix']=steps.get('prefix',0)+cw
        steps[k]=steps.get(k,0)+v
    steps['warm+input']=cin
    return model,arm,cost,terms,steps,labels,fix
if __name__=='__main__':
    import json
    res={}
    for (run,) in c.execute("select id from runs where task like 'oxc%' order by model,arm,rep").fetchall():
        model,arm,cost,terms,steps,labels,fix=analyse(run)
        res[run]=(model,arm,cost,terms,steps)
        tot=sum(steps.values())
        print(run,model,arm,f'${cost:.4f} chk{tot:.4f} fix@t{fix}','|'.join(f'{k}:{v:.4f}' for k,v in sorted(terms.items())),'||','|'.join(f'{k}:{v:.4f}' for k,v in sorted(steps.items())))
    json.dump(res,open('D:/Projects/epsilon/.audit/edge3/work/ho-oxc-project__oxc-22623/decomp.json','w'))
    # arm means and gaps
    for model in('opus','sonnet'):
        A={}
        for r,(m,a,cost,terms,steps) in res.items():
            if m!=model: continue
            A.setdefault(a,[]).append((cost,terms,steps))
        def mean(a,f): return sum(f(x) for x in A[a])/len(A[a])
        keysT=['args','think','text','cw','prefix','cr','warm','input']
        keysS=['prefix','explore','edit','testbuild','verify','dead','final','warm+input']
        print('\n==',model)
        for a in('candidate','codemode','default'):
            print(f'  {a:9} mean ${mean(a,lambda x:x[0]):.4f} median ${st.median([x[0] for x in A[a]]):.4f} T:',' '.join(f'{k}={mean(a,lambda x,k=k:x[1].get(k,0)):.4f}' for k in keysT),' S:',' '.join(f'{k}={mean(a,lambda x,k=k:x[2].get(k,0)):.4f}' for k in keysS))
        for b in('codemode','default'):
            print(f'  gap cand-{b}: total {mean("candidate",lambda x:x[0])-mean(b,lambda x:x[0]):+.4f}  T:',' '.join(f'{k}={mean("candidate",lambda x,k=k:x[1].get(k,0))-mean(b,lambda x,k=k:x[1].get(k,0)):+.4f}' for k in keysT),' S:',' '.join(f'{k}={mean("candidate",lambda x,k=k:x[2].get(k,0))-mean(b,lambda x,k=k:x[2].get(k,0)):+.4f}' for k in keysS))
