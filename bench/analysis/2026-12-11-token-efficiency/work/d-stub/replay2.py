# replay2: refined. Variants: kinds in {'file','all'}; X thresholds; TPC; dependency filter drops python boilerplate lines.
# Dep charge: low-case = extra turn + whole body re-read carried; expected = turn + min(body,1500 tok); high = turn + 400 tok.
# Finish overlap: share of saving from stubs at turns >= T-2; residual if run ends at last stub-eligible write (Lw):
#   carry counted only over requests <= Lw.
import sqlite3, json, re, sys, collections
src=open('D:/Projects/epsilon/.audit/edge3/work/d-stub/replay.py').read()
exec(src.split("runs=c.execute")[0])
TPC=float(sys.argv[1]) if len(sys.argv)>1 else 0.41
BOIL=re.compile(r"^(p|s|f|k|t|old|new|path|src|txt|data|anchor)\s*=\s*(open|['\"]|s\.|Path)|^assert |^import |^from \S+ import|open\(|^print\(|^with open|^\w+\s*=\s*\w+\.(read|replace|index)\(")
runs=c.execute("select id,model,source,cost,status,task from runs where arm='candidate' and source in ('swe-rebench','shellbench') and exp not like '%direct'").fetchall()
Xs=[300,1000,2000,4000]
res=collections.defaultdict(lambda: collections.defaultdict(float)); cost=collections.defaultdict(float); nr=collections.Counter()
deplist=[]
for rid,model,src_,rc,st,task in runs:
    p=PR[model]; key=(model,src_); cost[key]+=rc; nr[key]+=1
    T=c.execute("select max(idx) from turns where run=?",(rid,)).fetchone()[0]
    calls=c.execute("select turn,idx,cmd,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    for kinds in ('file','all'):
      for X in Xs:
        st=[(t,b,esc_len(b)*TPC-STUB_TOK,k) for t,i,cmd,r in calls for k,b in bodies(cmd or '') if len(b)>=X and (kinds=='all' or k=='file')]
        st=[s for s in st if s[2]>0]
        Lw=max([s[0] for s in st],default=None)
        R=res[(key,kinds,X)]
        for t,b,tok,k in st:
            nl=T-t
            if nl<=0: continue
            v=tok*(p['cw']+p['cr']*(nl-1)); R['gross']+=v
            if t>=T-2: R['last2']+=v
            if t<Lw: R['endw']+=tok*(p['cw']+p['cr']*(Lw-t-1))
        seen=''
        for t,i,cmd,r in calls:
            prior=[s for s in st if s[0]<t]
            if prior and cmd:
                hit=None
                for l in (l.strip() for l in cmd.split('\n')):
                    if len(l)<25 or BOIL.search(l) or l in seen: continue
                    for s in prior:
                        if l in s[1]: hit=(s,l); break
                    if hit: break
                if hit:
                    (st_,b,tok,k),l=hit; nl=T-t+1; f=p['cw']+p['cr']*max(nl-1,0)
                    R['ndep']+=1
                    R['dep_lo']+=p['turn']+tok*f+100*p['out']
                    R['dep_ex']+=p['turn']+min(tok,1500)*f+100*p['out']
                    R['dep_hi']+=p['turn']+400*f+100*p['out']
                    if t<Lw: R['dep_ex_endw']+=p['turn']+min(tok,1500)*(p['cw']+p['cr']*max(Lw-t,0))+100*p['out']
                    if kinds=='all' and X==1000: deplist.append((model,src_,rid,t,st_,l[:70]))
            cm=cmd or ''
            for k,b in bodies(cm):
                if len(b)>=X and (kinds=='all' or k=='file'): cm=cm.replace(b,'')
            seen+=cm+'\n'+(r or '')+'\n'
        fb=[s[2] for s in st if s[0]<T]
        R['nstub']+=len(st); R['runs']+=1 if st else 0
        if fb: R['verify']+=p['turn']+max(fb)*(p['cw']+p['cr'])+100*p['out']
print('TPC',TPC)
for key in sorted(cost):
    C=cost[key]; print(f"== {key} runs={nr[key]} arm cost ${C:.3f} (${C/nr[key]:.4f}/run)")
    for kinds in ('file','all'):
      for X in Xs:
        R=res[(key,kinds,X)]; g=R['gross']
        pc=lambda v: f"{100*v/C:5.2f}"
        print(f" {kinds:4s} X>={X:4d} stubs={int(R['nstub']):3d} runs={int(R['runs']):2d} gross={pc(g)} deps={int(R['ndep']):2d} net[lo/ex/hi]={pc(g-R['dep_lo'])}/{pc(g-R['dep_ex'])}/{pc(g-R['dep_hi'])} verify-all-runs={pc(g-R['dep_ex']-R['verify'])} last2={pc(R['last2'])} residual-if-end-at-last-write={pc(R['endw']-R['dep_ex_endw'])}")
print('deps (all, X>=1000):')
for d in deplist: print(' ',d)
