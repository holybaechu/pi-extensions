# Joint per-run replay of the deterministic levers, one pass, final-request parts kept separate
# so behaviour levers that remove the final request (finish) do not double count.
import sqlite3, json, re, sys, collections, math, pickle
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import blocks, render
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
PR={'opus':dict(o=20e-6,w=5e-6,r=0.2e-6),'sonnet':dict(o=10e-6,w=2.5e-6,r=0.1e-6)}
RP,RB=0.281,0.588
CAP=re.compile(r'omitted\. Full output|Full output saved|\[Showing lines')
def ltoks(lines,ind):
    t=0
    for l in lines:
        if l.startswith('  '): t+=ind+(len(l)-1)*RB
        elif l.endswith('/'): t+=(len(l)+1)*RP
        else:
            d,_,b=l.rpartition('/'); t+=(len(d)+1)*RP+(len(b)+1)*RB
    return t
# stub spans (copied from a-stub/replay.py)
HD=re.compile(r"<<(-?)[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)['\"]?")
def spans(cmd):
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
        mm=re.search(r'(?:>{1,2}\s*|tee\s+(?:-a\s+)?)(\S+)',seg); p=mm.group(1) if mm else ''
        out.append((s,e,p,seg)); cover.append((m.start(),e)); pos=(em.end() if em else len(cmd))
    for m in re.finditer(r"\b(?:python3?|node|perl)\s+-[ce]\s+(['\"])",cmd):
        q=m.group(1); i=m.end()
        if any(a<=m.start()<b for a,b in cover): continue
        j=i
        while True:
            j=cmd.find(q,j)
            if j<0: j=len(cmd);break
            if q=='"' and cmd[j-1]==chr(92): j+=1; continue
            break
        out.append((i,j,'',''))
    return out
TESTP=re.compile(r'(test|spec)',re.I)
WARM={259:0.0114-0.0005,345:0.0110-0.0005,428:0.0110-0.0005}
DOCS_T=500; STAB=680; STAB_NODOCS=180
runs=c.execute("select id,model,source,task,cost,status from runs where arm='candidate' and exp in ('confirm-opus-5-5-stock-pi','confirm-sonnet-5-5-stock-pi') and source in ('swe-rebench','shellbench')").fetchall()
R={}
for rid,m,src,task,cost,status in runs:
    p=PR[m]
    ts=c.execute("select idx,cache_read,cost from turns where run=? order by idx",(rid,)).fetchall()
    N=len(ts); cr0=ts[0][1]; Fcost=ts[-1][2]
    d=collections.defaultdict(float)
    def carry(tok,turn,key):
        # tokens produced/returned at turn `turn`: written in request turn+1, read in turn+2..N-1
        if turn+1>N-1: return
        pre=tok*p['w'] if turn+1<N-1 else 0.0
        pre+=tok*p['r']*max(N-1-(turn+2),0)
        fin=tok*(p['w'] if turn+1==N-1 else p['r'])
        d[key]+=pre; d[key+'_fin']+=fin
    for turn,tool,a,res,err in c.execute("select turn,tool,args_json,result,is_error from calls where run=? order by turn,idx",(rid,)):
        args=json.loads(a) if a else {}
        cmd=args.get('command','') if isinstance(args,dict) else ''
        # C1: timeout key. expected F_out=18, F_in=12; offset: 25% of calls get a 4-token `timeout N ` prefix
        if tool=='bash' and isinstance(args,dict) and 'timeout' in args:
            for sc,(F,Fin,P,q) in {'lo':(15,5,4,.45),'ex':(18,12,4,.25),'hi':(21,20,3,.10)}.items():
                d['C1_'+sc]+=(F-q*P)*p['o']
                if sc=='ex': carry(Fin-q*P,turn,'C1c')
                else: d['C1c_'+sc]+=0
            d['ncall']+=1
        # L1 group-only digest, mid indent (0.5 tok/indented line); series as increment
        res=res or ''
        L,bl=blocks(res)
        if bl and not CAP.search(res):
            for i,j in bl:
                seg=[x.rstrip('\r') for x in L[i:j]]
                raw=ltoks(seg,0)
                for var,ser in (('LG',False),('LS',True)):
                    r=render(seg,ser)
                    if len('\n'.join(r))>=len('\n'.join(seg)): continue
                    carry(raw-ltoks(r,0.5),turn,var)
        # S1 stubs >=2000 chars, successful calls, 0.40 tok/char, 35-token placeholder, no result note
        if not err and cmd:
            for s,e,path,seg in spans(cmd):
                if e-s<2000: continue
                tok=(len(json.dumps(cmd[s:e]))-2)*0.40-35
                if tok<=0: continue
                carry(tok,turn,'S1')
                if TESTP.search(path or ''): carry(tok,turn,'S1test')
    # docs drop (gray) and P1 stable-prefix breakpoint
    full = 1254
    docs_pre = DOCS_T*(p['r'] if cr0>=full else p['w']) + DOCS_T*p['r']*max(N-2,0)
    d['DOCS']=docs_pre; d['DOCS_fin']=DOCS_T*p['r'] if N>1 else 0
    hit = (cr0==567)
    d['P1']=STAB*(p['w']-p['r']) if hit else 0
    d['P1nd']=STAB_NODOCS*(p['w']-p['r']) if hit else 0
    d['W1']=WARM.get(rid,0.0)
    R[rid]=dict(model=m,src=src,task=task,cost=cost,status=status,N=N,F=Fcost,d=dict(d))
pickle.dump(R,open('D:/Projects/epsilon/.audit/edge3/work/portfolio/joint.pkl','wb'))
cells=collections.defaultdict(lambda: collections.defaultdict(float))
for rid,x in R.items():
    k=(x['model'],x['src']); cl=cells[k]; cl['cost']+=x['cost']; cl['n']+=1; cl['F']+=x['F']
    for kk,v in x['d'].items(): cl[kk]+=v
for k in sorted(cells):
    cl=cells[k]; C=cl['cost']
    print(k,'n=%d $/run=%.4f final-turn %.2f%%'%(cl['n'],C/cl['n'],100*cl['F']/C))
    for kk in ('C1_lo','C1_ex','C1_hi','C1c','C1c_fin','LG','LG_fin','LS','LS_fin','S1','S1_fin','S1test','S1test_fin','DOCS','DOCS_fin','P1','P1nd','W1'):
        print('   %-11s %6.2f%%'%(kk,100*cl[kk]/C))
