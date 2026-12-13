K=int(sys.argv[1]) if len(sys.argv)>1 else 24
KEEP=int(sys.argv[2]) if len(sys.argv)>2 else 0   # chars of the result's tail kept in the stub
STUB=30
TURN={'opus':0.0050,'sonnet':0.0019}
CPT={'swe-rebench':2.6,'shellbench':2.25}
def norm(s): return re.sub(r'\s+',' ',s)
def sh(s): return {hash(s[i:i+K]) for i in range(0,max(0,len(s)-K+1))}
def cat(cmd):
    x=re.sub(r"<<\s*'?(\w+)'?.*?\n\1\b",'',cmd or '',flags=re.S)
    x=re.sub(r'^\s*cd\s+\S+\s*(&&|;)\s*','',x)
    if re.search(r'\b(pytest|go test|mvn|gradle|cargo test|vitest|npm test|jest|tox|make test|unittest|cargo build|go build|tsc|mvnw|go vet|cargo check|ruff|mypy)\b',x): return 'test/build'
    if re.search(r'^\s*git\b',x): return 'git'
    if re.search(r'^\s*(cat\s*>|tee\s|python3?\s+-\s*<<|sed\s+-i|perl\s+-[pi])',cmd or ''): return 'write/edit'
    if re.search(r'^\s*(grep|rg|find|ls|tree|wc|du)\b',x): return 'search/list'
    if re.search(r'^\s*(cat|sed\s+-n|head|tail|nl|awk|strings|pdftotext|unzip|xxd|file|for)\b',x): return 'view'
    if re.search(r'^\s*python3?\b',x): return 'python-run'
    return 'other'
c=con()
agg=collections.defaultdict(lambda: collections.defaultdict(float))
for rid,model,src,task,st,cost,nt in runs(c):
    p=P[model]; T=turns(c,rid); C=calls(c,rid); n=len(T)
    th={r[0]:(r[1] or '') for r in c.execute("select idx,thinking from turns where run=?",(rid,))}
    args=collections.defaultdict(str)
    for cl in C: args[cl[0]]+='\n'+(cl[3] or cl[4] or '')
    outsh=[sh(norm((T[j][14] or '')+'\n'+th.get(j,'')+'\n'+args[j])) for j in range(n)]
    g=agg[(model,src)]; g['cost']+=cost
    for (turn,idx,tool,cmd,aj,ac,res,rc) in C:
        if not res: continue
        hid=res[:max(0,len(res)-KEEP)] if KEEP else res
        tok=len(hid)/CPT[src]; k=turn; L=max(0,n-k-2)
        normal=tok*(p['w']+p['r']*L)/1e6
        save=tok*((p['w']-p['i'])+p['r']*L)/1e6 - STUB*(p['w']+p['r']*max(0,L-1))/1e6
        R=sh(norm(hid)); own=set(outsh[k+1]) if k+1<n else set(); late=False
        for j in range(k+2,n):
            if (R & outsh[j])-own: late=True; break
            own|=outsh[j]
        net = save if not late else save - TURN[model] - normal
        cg=cat(cmd)
        for key in (cg,'ALL'):
            for sz,lab in ((0,'any'),(2000,'>=2k')):
                if rc>=sz:
                    g[(key,lab,'net')]+=net; g[(key,lab,'n')]+=1; g[(key,lab,'late')]+=late
for key in sorted(agg):
    g=agg[key]; C=g['cost']
    print(key,'K',K,'keep-tail',KEEP)
    for cg in ('test/build','git','python-run','search/list','view','other','ALL'):
        s=' '.join('%s n %3d late %3.0f%% net %+5.2f%%'%(lab,g[(cg,lab,'n')],100*g[(cg,lab,'late')]/max(1,g[(cg,lab,'n')]),100*g[(cg,lab,'net')]/C) for lab in ('any','>=2k'))
        print('   %-11s %s'%(cg,s))
