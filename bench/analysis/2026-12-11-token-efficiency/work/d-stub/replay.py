# Replay: stub heredoc / long quoted bodies of >= X chars in bash call arguments from the first
# request that re-sends them (request t+1). Saving = body tokens x (cache write once + cache read per later request).
# Dependencies: a later command line (>=25 chars, stripped) that appears in a stubbed body and in no earlier
# tool result and no earlier unstubbed command text -> the model needed its own text -> charged as a re-read.
import sqlite3, json, re, sys, collections
DB='file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro'
c=sqlite3.connect(DB,uri=True)
PR={'opus':dict(cw=5e-6,cr=0.2e-6,out=20e-6,turn=0.0050),'sonnet':dict(cw=2.5e-6,cr=0.1e-6,out=10e-6,turn=0.0019)}
TPC=float(sys.argv[1]) if len(sys.argv)>1 else 0.41   # tokens per JSON-escaped char (fit: 0.41)
STUB_TOK=30
HD=re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2[^\n]*\n")
def bodies(cmd):
    out=[]; pos=0
    while True:
        m=HD.search(cmd,pos)
        if not m: break
        delim=m.group(3); start=m.end()
        em=re.compile(r'^[ \t]*'+re.escape(delim)+r'[ \t]*$',re.M).search(cmd,start)
        end=em.start() if em else len(cmd)
        pre=cmd[max(0,m.start()-200):m.start()].split('\n')[-1]
        kind='file' if re.search(r'(cat|tee)\b[^|;&]*>{1,2}|tee\s',pre) and not re.search(r'\.(py|sh|js|mjs|rb|pl)\b',pre) else 'script'
        if re.search(r'cat\s*>{1,2}\s*\S+\.(py|sh|js|mjs)',pre): kind='script'
        if re.search(r'python|node|bash|sh\s+-|perl|ruby',pre): kind='script'
        out.append((kind,cmd[start:end]))
        pos=em.end() if em else len(cmd)
    # long python -c / node -e quoted bodies
    for m in re.finditer(r"(?:python3?|node|perl)\s+-[ce]\s+(['\"])(.*?)(?<![\x5c])\1",cmd,re.S):
        out.append(('script',m.group(2)))
    return out
def esc_len(s): return len(json.dumps(s))-2
runs=c.execute("select id,model,source,cost,status,task from runs where arm='candidate' and source in ('swe-rebench','shellbench') and exp not like '%direct'").fetchall()
Xs=[300,1000,2000,4000]
res=collections.defaultdict(lambda: collections.defaultdict(float))
cost=collections.defaultdict(float); nruns=collections.Counter()
detail=[]
for rid,model,src,rc,st,task in runs:
    p=PR[model]; key=(model,src)
    cost[key]+=rc; nruns[key]+=1
    turns=[r[0] for r in c.execute("select idx from turns where run=? order by idx",(rid,))]
    T=max(turns)
    calls=c.execute("select turn,idx,cmd,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    writes=[t for t,i,cmd,r in calls if any(k=='file' for k,b in bodies(cmd or ''))]
    Lw=max(writes) if writes else None
    for X in Xs:
        stubbed=[]  # (turn, body, tokens, kind)
        for t,i,cmd,r in calls:
            for kind,b in bodies(cmd or ''):
                if len(b)>=X:
                    tok=esc_len(b)*TPC-STUB_TOK
                    if tok>0: stubbed.append((t,b,tok,kind))
        gross=0; gross_last2=0; gross_endwrite=0; by_kind=collections.Counter()
        for t,b,tok,kind in stubbed:
            nl=T-t   # requests t+1..T
            if nl<=0: continue
            s=tok*(p['cw']+p['cr']*(nl-1)); gross+=s; by_kind[kind]+=s
            if t>=T-2: gross_last2+=s
            if Lw is not None and t<Lw:
                gross_endwrite+=tok*(p['cw']+p['cr']*(Lw-t-1))
        # dependencies
        dep_cost=0; ndep=0; deps=[]
        seen_text=''  # results + unstubbed command text shown so far
        for t,i,cmd,r in calls:
            prior=[(st_,b,tok,k) for st_,b,tok,k in stubbed if st_<t]
            if prior and cmd:
                lines=[l.strip() for l in cmd.split('\n') if len(l.strip())>=25]
                own=''.join(b for k,b in bodies(cmd))
                hit=None
                for l in lines:
                    if l in seen_text: continue
                    for st_,b,tok,k in prior:
                        if l in b:
                            hit=(st_,b,tok,l); break
                    if hit: break
                if hit:
                    st_,b,tok,l=hit; ndep+=1
                    nl=T-t+1
                    # expected charge: one extra turn + body re-read as a result carried from this turn on + ~100 output tok
                    dep_cost+=p['turn']+tok*(p['cw']+p['cr']*max(nl-1,0))+100*p['out']
                    deps.append((rid,t,st_,l[:80]))
            # update shown text: command with stubbed bodies removed, plus result
            cm=cmd or ''
            for k,b in bodies(cm):
                if len(b)>=X: cm=cm.replace(b,'')
            seen_text+=cm+'\n'+(r or '')+'\n'
        R=res[(key,X)]
        R['gross']+=gross; R['last2']+=gross_last2; R['endwrite']+=gross_endwrite
        R['dep']+=dep_cost; R['ndep']+=ndep; R['nstub']+=len(stubbed)
        R['file']+=by_kind['file']; R['script']+=by_kind['script']
        R['runs_with']+= 1 if stubbed else 0
        # pessimistic: one verification re-read per run of largest stubbed file body before final turn
        fb=[(tok) for st_,b,tok,k in stubbed if k=='file']
        if fb: R['verify']+=p['turn']+max(fb)*(p['cw']+p['cr'])+100*p['out']
        if X==1000: detail+= deps
for key in sorted(cost):
    print(f"== {key} runs={nruns[key]} cost=${cost[key]:.3f}")
    for X in Xs:
        R=res[(key,X)]; C=cost[key]
        net=R['gross']-R['dep']
        print(f"X>={X:5d} stubs={int(R['nstub']):3d} runs_with={int(R['runs_with']):2d} gross={100*R['gross']/C:5.2f}% (file {100*R['file']/C:4.2f} script {100*R['script']/C:4.2f}) deps={int(R['ndep'])} depcost={100*R['dep']/C:4.2f}% net={100*net/C:5.2f}% low(net-verify)={100*(net-R['verify'])/C:5.2f}% last2turns={100*R['last2']/C:4.2f}% if-end-at-last-write={100*R['endwrite']/C:4.2f}%")
print('deps at X>=1000:')
for d in detail: print(' ',d)
