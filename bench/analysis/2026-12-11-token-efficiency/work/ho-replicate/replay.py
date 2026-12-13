# Joint per-run replay (adapted from work/portfolio/joint.py after checking it), run on either DB.
# Levers: C1 timeout key removed; W1 warming during long calls (Sonnet misses); P1 breakpoint before the first task-specific
# system section; LG grouped listings; DOCS docs section removed. Also item 4 (S1 file-body carry) and item 5 (listing share).
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/ho-replicate')
sys.dont_write_bytecode=True
from base import *
from lcommon import blocks, render
import math, pickle
W=sys.argv[1]   # 'cf' or 'ho'
c=db(W)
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
WRITES=re.compile(r"open\([^)]*['\"][wa]b?['\"]|\.write_text\(|\.write\(|\.save\(|to_csv\(|to_excel\(|json\.dump\(|writeFileSync|>\s*\S")
DOCS_T=500; STAB=680; STAB_NODOCS=180
if W=='ho': HIT0,FULL=563,1250
else: HIT0,FULL=567,1254
runs=cand_runs(c,W,'candidate',('swe-rebench','shellbench'))
R={}
for rid,m,src,task,cost,status,_ in runs:
    p=PR[m]
    ts=c.execute("select idx,cache_read,cache_write,cost from turns where run=? order by idx",(rid,)).fetchall()
    N=len(ts); cr0=ts[0][1]; Fcost=ts[-1][3]
    warm_c=c.execute("select c_warm from runs where id=?",(rid,)).fetchone()[0] or 0
    d=collections.defaultdict(float)
    def carry(tok,turn,key):
        if turn+1>N-1: return
        pre=tok*p['w'] if turn+1<N-1 else 0.0
        pre+=tok*p['r']*max(N-1-(turn+2),0)
        fin=tok*(p['w'] if turn+1==N-1 else p['r'])
        d[key]+=pre; d[key+'_fin']+=fin
    ms=collections.defaultdict(int)
    for turn,tool,a,res,err,tm in c.execute("select turn,tool,args_json,result,is_error,tool_ms from calls where run=? order by turn,idx",(rid,)):
        ms[turn]=max(ms[turn],tm or 0)
        args=json.loads(a) if a else {}
        cmd=args.get('command','') if isinstance(args,dict) else ''
        if tool=='bash' and isinstance(args,dict) and 'timeout' in args:
            for sc,(F,Fin,P,q) in {'lo':(15,5,4,.45),'ex':(18,12,4,.25),'hi':(21,20,3,.10)}.items():
                d['C1_'+sc]+=(F-q*P)*p['o']
                if sc=='ex': carry(Fin-q*P,turn,'C1c')
            d['ncall']+=1
        res=res or ''
        L,bl=blocks(res)
        if bl:
            capped=bool(CAP.search(res))
            for i,j in bl:
                seg=[x.rstrip('\r') for x in L[i:j]]
                raw=ltoks(seg,0)
                carry(raw,turn,'LIST')            # item 5: listing share (all blocks, capped included)
                if capped: continue
                r=render(seg,False)
                if len('\n'.join(r))>=len('\n'.join(seg)): continue
                carry(raw-ltoks(r,0.5),turn,'LG')
        if not err and cmd:
            for s,e,path,seg in spans(cmd):
                if e-s<2000: continue
                body=cmd[s:e]
                tok=(len(json.dumps(body))-2)*0.40-35
                if tok<=0: continue
                carry(tok,turn,'S1')
                if path or WRITES.search(body): carry(tok,turn,'S1w')
            # whole-argument view: >=2000 chars of arguments and the command writes a file
            if len(a)>=2000 and WRITES.search(cmd): carry(len(a)*0.40,turn,'ARGW')
    # W1: a miss after a long call; warming keeps the prefix: saving = (prefix)*(w-r) - warm calls*(prefix*r)
    for (i0,cr_a,cw_a,_),(i1,cr_b,cw_b,_) in zip(ts,ts[1:]):
        prev=cr_a+cw_a
        if cr_b < prev-2000 and ms[i0]>=280000:
            nw=max(1,int(ms[i0]/1000//270))
            d['W1']+=(prev-cr_b)*(p['w']-p['r']) - nw*(prev*p['r']+50*p['o'])
    d['DOCS']=DOCS_T*(p['r'] if cr0>=FULL else p['w']) + DOCS_T*p['r']*max(N-2,0)
    d['DOCS_fin']=DOCS_T*p['r'] if N>1 else 0
    hit=(cr0==HIT0)
    d['P1']=STAB*(p['w']-p['r']) if hit else 0
    d['P1nd']=STAB_NODOCS*(p['w']-p['r']) if hit else 0
    R[rid]=dict(model=m,src=src,task=task,cost=cost,warm=warm_c,status=status,N=N,F=Fcost,d=dict(d))
pickle.dump(R,open(f'D:/Projects/epsilon/.audit/edge3/work/ho-replicate/replay_{W}.pkl','wb'))
def tot(x,k): return x['d'].get(k,0)+x['d'].get(k+'_fin',0)
BUNDLES={
 'C1(ex)':       lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0),
 'W1':           lambda x: x['d'].get('W1',0),
 'P1':           lambda x: x['d'].get('P1',0),
 'LG':           lambda x: tot(x,'LG'),
 'DOCS(+P1nd-P1)': lambda x: tot(x,'DOCS')+x['d'].get('P1nd',0)-x['d'].get('P1',0),
 'bundle_noDocs':lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0)+x['d'].get('W1',0)+x['d'].get('P1',0)+tot(x,'LG'),
 'bundle_withDocs':lambda x: tot(x,'C1c')+x['d'].get('C1_ex',0)+x['d'].get('W1',0)+tot(x,'LG')+tot(x,'DOCS')+x['d'].get('P1nd',0),
 'bundle_lo':    lambda x: x['d'].get('C1_lo',0)+x['d'].get('W1',0)*0.5+x['d'].get('P1',0)*0.5+tot(x,'LG'),
 'bundle_hi':    lambda x: x['d'].get('C1_hi',0)+tot(x,'C1c')*20/8+x['d'].get('W1',0)+x['d'].get('P1',0)+tot(x,'LG')+tot(x,'DOCS')+x['d'].get('P1nd',0)-x['d'].get('P1',0),
}
print('DB',W,'(percent of recorded cost; held-out recorded cost excludes warming calls)')
for m,s in CELLS:
    xs=[x for x in R.values() if x['model']==m and x['src']==s]; C=sum(x['cost'] for x in xs); n=len(xs)
    print(f"{m} {s} n={n} $/run={C/n:.4f} warm(outside cost)={100*sum(x['warm'] for x in xs)/C:.2f}% final-turn={100*sum(x['F'] for x in xs)/C:.2f}%")
    print('   item4 S1 (bodies>=2000 ch, all) %.2f%% (pre-final %.2f + final %.2f); S1 writing a file %.2f%% (final %.2f); whole args>=2000 that write %.2f%% (final %.2f)'%(
        100*sum(tot(x,'S1') for x in xs)/C,100*sum(x['d'].get('S1',0) for x in xs)/C,100*sum(x['d'].get('S1_fin',0) for x in xs)/C,
        100*sum(tot(x,'S1w') for x in xs)/C,100*sum(x['d'].get('S1w_fin',0) for x in xs)/C,100*sum(tot(x,'ARGW') for x in xs)/C,100*sum(x['d'].get('ARGW_fin',0) for x in xs)/C))
    print('   item5 listing blocks share %.2f%%; grouping removes %.2f%% (%.0f%% of listing cost)'%(100*sum(tot(x,'LIST') for x in xs)/C,100*sum(tot(x,'LG') for x in xs)/C,100*sum(tot(x,'LG') for x in xs)/max(1e-9,sum(tot(x,'LIST') for x in xs))))
    print('   '+'  '.join('%s %.2f%%'%(k,100*sum(f(x) for x in xs)/C) for k,f in BUNDLES.items()))
for m in ('opus','sonnet'):
    for b in ('bundle_noDocs','bundle_withDocs','bundle_lo','bundle_hi'):
        tasks=collections.defaultdict(lambda:[0.0,0.0])
        for x in R.values():
            if x['model']!=m: continue
            tasks[x['task']][0]+=x['cost']; tasks[x['task']][1]+=BUNDLES[b](x)
        lg=[math.log(1-v[1]/v[0]) for v in tasks.values()]
        per=[100*v[1]/v[0] for v in tasks.values()]
        print(f"{m} {b}: geo-mean over {len(tasks)} coding tasks {100*(1-math.exp(sum(lg)/len(lg))):.2f}% (per task {min(per):.1f}..{max(per):.1f})")
