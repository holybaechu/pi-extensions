# Independent replay of stubbing own long call-argument bodies (heredocs, python/node -c) from request t+1.
import sqlite3,json,re,sys,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
TPC=float(sys.argv[1]) if len(sys.argv)>1 else 0.40
PR={'opus':dict(cw=5e-6,cr=0.2e-6,out=20e-6,turn=0.0050),'sonnet':dict(cw=2.5e-6,cr=0.1e-6,out=10e-6,turn=0.0019)}
STUB=35; NOTE=30   # placeholder tokens left in input, note tokens added to the result
HD=re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)['\"]?")
def spans(cmd):
    """return list of (kind,start,end) body spans; heredocs first, then -c strings outside heredocs"""
    out=[];pos=0;cover=[]
    while True:
        m=HD.search(cmd,pos)
        if not m: break
        nl=cmd.find('\n',m.end())
        if nl<0: break
        d=m.group(3)
        em=re.compile(r'^[ \t]*'+re.escape(d)+r'[ \t]*$',re.M).search(cmd,nl+1)
        s=nl+1; e=em.start() if em else len(cmd)
        line=cmd[cmd.rfind('\n',0,m.start())+1:m.start()]
        seg=re.split(r'&&|\|\||;',line)[-1]
        if re.search(r'\b(python3?|node|perl|ruby|bash|sh|psql|sqlite3)\b',seg): k='script'
        elif re.search(r'(cat|tee)\b[^|]*?(>{1,2}\s*|tee\s+(-a\s+)?)(\S+)',seg):
            mm=re.search(r'(?:>{1,2}\s*|tee\s+(?:-a\s+)?)(\S+)',seg); p=mm.group(1) if mm else ''
            k='script' if re.search(r'\.(py|sh|js|mjs|ts|rb|pl)$',p) else 'file'
        else: k='other'
        out.append((k,s,e)); cover.append((m.start(),e)); pos=(em.end() if em else len(cmd))
    for m in re.finditer(r"\b(?:python3?|node|perl)\s+-[ce]\s+(['\"])",cmd):
        q=m.group(1); i=m.end()
        if any(a<=m.start()<b for a,b in cover): continue
        j=i
        while True:
            j=cmd.find(q,j)
            if j<0: j=len(cmd);break
            if q=='"' and cmd[j-1]==chr(92): j+=1; continue
            break
        out.append(('script',i,j))
    return out
BOIL=re.compile(r"^(p|s|f|path|src|txt|data|old|new)\s*=\s*(open|Path|['\"])|open\(|^print\(|^assert |^with open|\.read\(\)|\.write\(")
def esc(s): return len(json.dumps(s))-2
runs=c.execute("select id,model,source,cost,status,task from runs where arm='candidate' and exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi') and source in ('swe-rebench','shellbench')").fetchall()
Xs=[300,1000,2000,4000]
cost=collections.defaultdict(float);nr=collections.Counter()
R=collections.defaultdict(lambda:collections.defaultdict(float))
deps=[]; multi=collections.Counter()
for rid,model,src,rc,status,task in runs:
    p=PR[model];key=(model,src);cost[key]+=rc;nr[key]+=1
    T=c.execute("select max(idx) from turns where run=?",(rid,)).fetchone()[0]
    ncall={t:n for t,n in c.execute("select turn,count(*) from calls where run=? group by turn",(rid,))}
    calls=c.execute("select turn,idx,cmd,result,is_error,exit_code from calls where run=? order by turn,idx",(rid,)).fetchall()
    final_text=c.execute("select text from turns where run=? and idx=?",(rid,T)).fetchone()[0] or ''
    for X in Xs:
      for kinds in ('all','file'):
        A=R[(key,X,kinds)]
        st=[]
        for t,i,cmd,res,err,ex in calls:
            if err: continue          # successful calls only
            for k,s,e in spans(cmd or ''):
                if e-s<X or (kinds=='file' and k!='file'): continue
                tok=esc(cmd[s:e])*TPC-STUB
                if tok<=0: continue
                st.append((t,i,cmd[s:e],tok,k))
                if ncall.get(t,1)>1 and i<max(ii for tt,ii,*_ in calls if tt==t): A['notlast']+=1
        lastw=max((s[0] for s in st),default=None)
        for t,i,b,tok,k in st:
            n=T-t
            if n<=0: continue
            v=tok*(p['cw']+p['cr']*(n-1)) - NOTE*(p['cw']+p['cr']*(n-1))
            A['gross']+=v; A['n']+=1
            A['finalreq']+=tok*(p['cw'] if n==1 else p['cr'])   # request T alone
            if t>=T-2: A['last2']+=v
            if t<lastw: A['endw']+=tok*(p['cw']+p['cr']*(lastw-t-1))
        A['runs']+=1 if st else 0
        # dependencies: later command lines (>=20 chars) contained in an earlier stubbed body, not visible elsewhere before
        vis=''
        stubset={}
        for t,i,cmd,res,err,ex in calls:
            prior=[s for s in st if s[0]<t]
            if prior and cmd:
                own=[cmd[s:e] for _,s,e in spans(cmd)]
                hit=None
                for l in cmd.split('\n'):
                    l=l.strip()
                    if len(l)<20 or l.startswith(('import ','from ','#!')) or BOIL.search(l) or l in vis: continue
                    for s in prior:
                        if l in s[2]: hit=(s,l);break
                    if hit:break
                if hit:
                    s,l=hit; n=T-t+1
                    A['ndep']+=1
                    A['dep']+=p['turn']+min(s[3],1500)*(p['cw']+p['cr']*max(n-1,0))+100*p['out']
                    A['dep_lo']+=p['turn']+s[3]*(p['cw']+p['cr']*max(n-1,0))+100*p['out']
                    if X==2000 and kinds=='all': deps.append((model,src,rid,status,s[0],t,l[:70]))
            cm=cmd or ''
            for _,s,e in sorted(spans(cm),key=lambda x:-x[1]):
                if any(b[0]==t and b[1]==i and b[2]==cm[s:e] for b in st): cm=cm[:s]+cm[e:]
            vis+=cm+'\n'+(res or '')+'\n'
for key in sorted(cost):
    C=cost[key]; print(f"== {key} runs={nr[key]} cost ${C:.3f} (${C/nr[key]:.4f}/run)")
    for X in Xs:
        for kinds in ('all','file'):
            A=R[(key,X,kinds)];pc=lambda v:f"{100*v/C:5.2f}"
            print(f"  {kinds:4s} X>={X:4d} stubs={int(A['n']):3d} runs={int(A['runs']):2d} notlast={int(A['notlast'])} gross={pc(A['gross'])} deps={int(A['ndep'])} net_ex={pc(A['gross']-A['dep'])} net_lo={pc(A['gross']-A['dep_lo'])} finalreq={pc(A['finalreq'])} last2={pc(A['last2'])} endw={pc(A['endw'])}")
print('deps X>=2000 all:')
for d in deps: print(' ',d)
