import sqlite3, re, json, sys, statistics as st
sys.stdout.reconfigure(encoding='utf-8')
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
PR={'opus':(20,5,0.2,4),'sonnet':(10,2.5,0.1,2)}
FIT={('opus','candidate'):(0.363,87),('opus','codemode'):(0.470,40),('opus','default'):(0.430,78),
     ('sonnet','candidate'):(0.445,68),('sonnet','codemode'):(0.469,49),('sonnet','default'):(0.476,68)}
MAINFILE=re.compile(r'src/main/java[^\s\'"]*\.java|(?<![\w/])(TimeSeriesShard|TimeSeriesBucket|PageManager|TimeSeriesEngine)\.java')
def writes_main(tool, cmd, args):
    s = cmd or ''
    if tool=='edit' or tool=='write':
        p=json.loads(args).get('path','')
        return 'src/main' in p
    if tool=='codemode':
        return bool(re.search(r'tools\.(edit|write)\(', s)) and bool(re.search(r'src/main[^"`\']*\.java', s)) and not re.search(r'tools\.(edit|write)\(\{\s*path:\s*["`\'][^"`\']*src/test', s)
    # bash
    if re.search(r"open\([^)]*,\s*'w'\)|open\(\w+,\s*\"w\"\)|\.write\(s\)|sed -i|cat >|tee ", s):
        # what file?
        if re.search(r"p\s*=\s*'[^']*(src/main|^(?!.*test)[^']*(Shard|Bucket|PageManager|Engine)\.java)", s) or re.search(r"(f|p)\s*=\s*'(?!src/test)[^']*(TimeSeriesShard|TimeSeriesBucket|PageManager|TimeSeriesEngine)\.java'",s) or re.search(r"sed -i[^\n]*src/main",s):
            return True
    return False
def kind_of(tool, cmd, res):
    s=cmd or ''
    if tool=='read': return 'explore'
    if tool in ('edit','write'): return 'edit'
    if tool=='codemode':
        ed = bool(re.search(r'tools\.(edit|write)\(', s)) or bool(re.search(r"open\(.*'w'\)|sed -i|cat >",s))
    else:
        ed = bool(re.search(r"open\([^)]*['\"]w['\"]\)|\.write\(|sed -i|cat > |cat >>|git checkout |git stash|cp [^|;&]*\.java", s))
    mvnw = 'mvnw' in s
    sysmvn = bool(re.search(r'(^|[;&(|]\s*)mvn ', s)) and not mvnw
    probe = bool(re.search(r'which (-a )?mvn|ls ~/.m2|mvn -v|java -version|ls /usr/share/maven|cat \$\(which mvn\)|ls /arcadedb/mvnw|settings.xml', s))
    sres = res or ''
    if sysmvn and 'plexus.classworlds' in sres:
        return 'edit+deadend' if ed else 'deadend'
    if probe and not mvnw: return 'deadend'
    if ed and mvnw: return 'edit+test'
    if ed: return 'edit'
    if mvnw: return 'test'
    if re.search(r'surefire-reports', s): return 'test'
    if re.search(r'git diff', s) and not re.search(r'sed -n|grep -n', s): return 'diff'
    return 'explore'
out=[]
summary={}
for rid,model,arm,rep,status,cost,cw_warm in db.execute("select id,model,arm,rep,status,cost,c_warm from runs where task like 'ArcadeData%' order by model,arm,rep").fetchall():
    po,pw,pr,pi=PR[model]; a,frame=FIT[(model,arm)]
    turns=db.execute("select idx,input,output,cache_read,cache_write,cost,thinking_chars,text_chars,n_calls from turns where run=? order by idx",(rid,)).fetchall()
    calls={}
    for t,i,tool,cmd,args,ac,res,rc,ms in db.execute("select turn,idx,tool,cmd,args_json,arg_chars,result,result_chars,tool_ms from calls where run=? order by turn,idx",(rid,)):
        calls.setdefault(t,[]).append(dict(tool=tool,cmd=cmd,args=args,ac=ac,res=res,rc=rc,ms=ms))
    # fix point: first main-source write with args > 1200 chars
    fix=None
    for t in sorted(calls):
        for c in calls[t]:
            if writes_main(c['tool'],c['cmd'],c['args']) and c['ac']>1200:
                fix=t;break
        if fix is not None: break
    nT=len(turns)
    lab={}  # cost buckets
    def add(k,v): lab[k]=lab.get(k,0)+v
    pterm={}
    def addp(k,v): pterm[k]=pterm.get(k,0)+v
    blocks=[]  # (kind, tokens) in context
    turnkind={}
    for (idx,inp,o,cr,cw,c,thc,txc,nc) in turns:
        cl=calls.get(idx,[])
        for c_ in cl:
            k=kind_of(c_['tool'],c_['cmd'],c_['res'])
            if fix is not None and idx>fix:
                k=k.replace('test','verify').replace('diff','verify')
            elif k=='diff': k='verify'
            c_['k']=k
        if not cl:
            tk='final' if txc>0 else 'deadend'   # hung call not recorded
        else:
            tk=cl[0]['k'].split('+')[0]
        turnkind[idx]=tk
        # output split
        argtok=sum(a*c_['ac']+frame for c_ in cl)
        if not cl and txc==0: argtok=o  # hung call args
        txt=txc/4.0
        th=o-argtok-txt
        if th<0:
            sc=(o)/(argtok+txt) if argtok+txt>0 else 0; argtok*=sc; txt*=sc; th=0
        addp('out_args',argtok*po/1e6); addp('out_think',th*po/1e6); addp('out_text',txt*po/1e6)
        # args by call kind
        if cl:
            for c_ in cl:
                kk=c_['k'].split('+')[0]
                add(kk, (a*c_['ac']+frame)*(argtok/ (sum(a*x['ac']+frame for x in cl) or 1))*po/1e6)
        else:
            add(tk, argtok*po/1e6)
        add(tk,(th+txt)*po/1e6)
        # cache write: turn idx writes previous turn's output + results
        addp('cache_write',cw*pw/1e6); addp('cache_read',cr*pr/1e6); addp('input',inp*pi/1e6)
        if idx==0:
            add('prefix',cw*pw/1e6+inp*pi/1e6); blocks.append(('prefix',cw+cr+inp))
        else:
            prev=turns[idx-1]; pcl=calls.get(idx-1,[])
            own=min(prev[2],cw); rest=cw-own
            pk=turnkind[idx-1]
            add(pk,own*pw/1e6); blocks.append((pk,own))
            rtot=sum(c_['rc'] for c_ in pcl)
            for c_ in pcl:
                kk=c_['k'].split('+')[-1]
                if kk=='edit' and c_['rc']>1500: kk='explore'  # compound edit+read: result is a read
                share=rest*c_['rc']/rtot if rtot else 0
                add(kk,share*pw/1e6); blocks.append((kk,share))
            if not pcl: add(pk,rest*pw/1e6)
            add('turn_overhead_input',inp*pi/1e6)
        # cache read: distribute over blocks
        tot=sum(b for _,b in blocks[:-0 or None]) or 1
        # blocks that are already in cache at turn idx: all blocks except those just written this turn
        nb = len(blocks)
        # approximate: distribute cr over all blocks proportionally (cache read = context minus newly written)
        for k,b in blocks:
            add(k, cr*pr/1e6*b/tot)
    
    tot=sum(lab.values())
    nk={}
    for t,cl in calls.items():
        for c_ in cl: nk[c_['k']]=nk.get(c_['k'],0)+1
    summary[rid]=dict(model=model,arm=arm,rep=rep,status=status,cost=cost,lab=lab,pterm=pterm,fix=fix,nk=nk,nT=nT)
    print(f"{rid} {model} {arm} r{rep} {status} ${cost:.3f} sum${tot:.3f} fix@{fix} turns{nT}")
    print('   kinds $:', {k:round(v,3) for k,v in sorted(lab.items(),key=lambda x:-x[1])})
    print('   terms $:', {k:round(v,3) for k,v in pterm.items()})
    print('   calls:', nk)
    if '-v' in sys.argv:
        for t in sorted(calls):
            for c_ in calls[t]:
                print('      t%d %-13s %5d %6d | %s'%(t,c_['k'],c_['ac'],c_['rc'],(c_['cmd'] or '').replace(chr(10),' ')[:150]))
json.dump(summary,open('D:/Projects/epsilon/.audit/edge3/work/ho-ArcadeData__arcadedb-4/summary.json','w'),indent=1)
