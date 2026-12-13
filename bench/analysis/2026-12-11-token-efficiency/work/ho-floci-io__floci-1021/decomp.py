import sqlite3,re,statistics as st,json,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/heldout.db')
PR={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
EDIT=re.compile(r"tools\.(edit|write)\(|python3 -|cat >|sed -i|node /tmp|\.writeFileSync|>> ?docs")
TEST=re.compile(r"mvnw|mvn ")
def kinds(tool,cmd,res):
    dead = 'python3: command not found' in (res or '')
    e = tool in('edit','write') or bool(EDIT.search(cmd or ''))
    t = bool(TEST.search(cmd or ''))
    if dead and e:
        # whole python edit failed
        if tool=='bash' and cmd.lstrip().startswith(('cd','python3')) and cmd.count('python3')>=1 and 'node' not in cmd:
            return 'dead','dead'
    if not e and not t and re.search(r'surefire-reports|git status|git diff(?! --stat)',cmd or ''):
        return 'verify','verify'
    a = 'edit' if e else ('test' if t else 'explore')
    r = 'test' if t else ('edit' if e else 'explore')
    return a,r
runs=db.execute("select id,model,arm,rep,status,cost,turns,c_output,c_write,c_read,c_input,t_output,t_write,result_chars,system_chars,tools_chars,user_chars from runs where task like 'floci%' order by model,arm,rep").fetchall()
out={}
for (rid,model,arm,rep,status,cost,nt,co,cw,cr,ci,to,tw,rc,sc,tc,uc) in runs:
    p=PR[model]
    turns=db.execute("select idx,output,cache_write,cache_read,c_output,c_write,c_read,thinking_chars,text_chars,call_chars,n_calls from turns where run=? order by idx",(rid,)).fetchall()
    calls=db.execute("select turn,idx,tool,cmd,arg_chars,result,result_chars from calls where run=? order by turn,idx",(rid,)).fetchall()
    bycall={}
    for c in calls: bycall.setdefault(c[0],[]).append(c)
    # find first passing test turn for 'verify'
    lastedit=max([c[0] for c in calls if kinds(c[2],c[3],c[5])[0]=='edit'] or [-1])
    acc={}
    def add(k,term,v): acc.setdefault(k,{}).setdefault(term,0.0); acc[k][term]+=v
    N=len(turns)
    for ti,(idx,o,wtok,rtok,c_o,c_w,c_r,thc,txc,cc,nc) in enumerate(turns):
        cl=bycall.get(idx,[])
        final = nc==0
        # output split by chars: thinking, text, args (+ fixed per-call frame folded into args)
        tot=max(1,thc+txc+sum(c[4] for c in cl))
        lab_turn='final' if final else None
        ks=[kinds(c[2],c[3],c[5]) for c in cl]
        if not final:
            # turn label for thinking/text = first call's arg kind (edit/test priority)
            ak=[k[0] for k in ks]
            lab_turn = 'dead' if 'dead' in ak and len(set(ak))==1 else ('edit' if 'edit' in ak else ('test' if 'test' in ak else 'explore'))
            if idx>lastedit and lab_turn in('explore','test'): lab_turn='verify'
        add(lab_turn,'out_think',c_o*thc/tot); add(lab_turn,'out_text',c_o*txc/tot)
        for c,k in zip(cl,ks):
            a=k[0]
            if idx>lastedit and a in('explore','test'): a='verify'
            add(a,'out_args',c_o*c[4]/tot)
        # cache write of this turn: belongs to previous turn's content (args+results+text) ; turn0 = prefix
        if ti==0:
            add('prefix','write',c_w); add('prefix','read',c_r)
        else:
            pidx=turns[ti-1][0]; pcl=bycall.get(pidx,[]); pks=[kinds(c[2],c[3],c[5]) for c in pcl]
            pth,ptx=turns[ti-1][7],turns[ti-1][8]
            items=[]
            plab='final'
            for c,k in zip(pcl,pks):
                a,r=k
                if pidx>lastedit and a in('explore','test'): a='verify'
                if pidx>lastedit and r in('explore','test'): r='verify'
                items.append((a,c[4])); items.append((r,c[6] or 0))
            ak=[k[0] for k in pks]
            tl='dead' if ak and set(ak)=={'dead'} else ('edit' if 'edit' in ak else ('test' if 'test' in ak else 'explore'))
            if pidx>lastedit and tl in('explore','test'): tl='verify'
            items.append((tl,pth+ptx))
            s=max(1,sum(v for _,v in items))
            for l,v in items: add(l,'write',c_w*v/s)
            # reads: allocate by content age: approximate with share of cached content
    # reads: allocate each run's read cost by (chars of item * later turns)
    weights=[]
    for ti,(idx,*_) in enumerate(turns):
        later=N-1-ti
        cl=bycall.get(idx,[]); ks=[kinds(c[2],c[3],c[5]) for c in cl]
        for c,k in zip(cl,ks):
            a,r=k
            if idx>lastedit and a in('explore','test'): a='verify'
            if idx>lastedit and r in('explore','test'): r='verify'
            weights.append((a,c[4]*later)); weights.append((r,(c[6] or 0)*later))
    prefix_chars=(sc or 0)+(tc or 0)+(uc or 0)
    weights.append(('prefix',prefix_chars*(N-1)))
    s=sum(v for _,v in weights)
    cr_rest=cr-acc.get('prefix',{}).get('read',0)
    for l,v in weights: add(l,'read',cr_rest*v/s)
    out[rid]=dict(model=model,arm=arm,rep=rep,status=status,cost=cost,acc=acc,ci=ci)
json.dump(out,open('D:/Projects/epsilon/.audit/edge3/work/ho-floci-io__floci-1021/decomp.json','w'),indent=1)
# per arm mean
KS=['prefix','explore','edit','test','verify','dead','final']
TERMS=['out_args','out_think','out_text','write','read']
for model in('opus','sonnet'):
  print('==',model)
  M={}
  for arm in('candidate','codemode','default'):
    rs=[v for v in out.values() if v['model']==model and v['arm']==arm]
    m={}
    for v in rs:
      for k,d in v['acc'].items():
        for t,x in d.items(): m[(k,t)]=m.get((k,t),0)+x/len(rs)
    M[arm]=m
    print(arm,'mean cost %.4f'%(sum(v['cost'] for v in rs)/3), 'sumcheck %.4f'%(sum(m.values())+sum(v['ci'] for v in rs)/3))
  for arm in('candidate','codemode','default'):
    m=M[arm]
    print(arm.ljust(10),' '.join('%s=%.4f'%(k,sum(m.get((k,t),0) for t in TERMS)) for k in KS))
    print(' '*10,' '.join('%s=%.4f'%(t,sum(m.get((k,t),0) for k in KS)) for t in TERMS))
  for base in('codemode','default'):
    print('gap cand-%s by kind:'%base,' '.join('%s=%+.4f'%(k,sum(M['candidate'].get((k,t),0)-M[base].get((k,t),0) for t in TERMS)) for k in KS))
    print('gap cand-%s by term:'%base,' '.join('%s=%+.4f'%(t,sum(M['candidate'].get((k,t),0)-M[base].get((k,t),0) for k in KS)) for t in TERMS))

print()
for rid,v in sorted(out.items(), key=lambda x:(x[1]['model'],x[1]['arm'],x[1]['rep'])):
    print(rid,v['model'],v['arm'],v['rep'],v['status'],'%.4f'%v['cost'],' '.join('%s=%.4f'%(k,sum(v['acc'].get(k,{}).values())) for k in KS))
