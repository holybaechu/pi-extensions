import sqlite3,json,re,os,tarfile,difflib,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from parse import *
db=sqlite3.connect(DB,uri=True)
PRICE={'opus':dict(out=20,cw=5,cr=0.2),'sonnet':dict(out=10,cw=2.5,cr=0.1)}
ARG_CPT=2.45; RES_CPT=2.4
runs={r[0]:dict(id=r[0],model=r[1],arm=r[2],task=r[3],source=r[4],status=r[5],cost=r[6],turns=r[7],trial=r[8],exp=r[9]) for r in db.execute("select id,model,arm,task,source,status,cost,turns,trial_dir,exp from runs where source in ('swe-rebench','shellbench')")}
nturns={r[0]:r[1] for r in db.execute("select run,count(*) from turns group by run")}
def rawlen(o):
    if isinstance(o,str): return len(o)
    if isinstance(o,dict): return sum(rawlen(v) for k,v in o.items())
    if isinstance(o,list): return sum(rawlen(v) for v in o)
    return len(str(o))

def ops_for_call(tool,args,cmd):
    """returns list of op dicts with method,file,old,new (strings when available),chars fields"""
    res=[]
    def add_pair(method,f,old,new,raw=None):
        d=pair(old,new); d.update(method=method,file=f,kind='pair',raw=raw if raw is not None else len(old)+len(new),newtext=new[d['restated_new'] and 0:] ,oldtext=old)
        p,s=affix(old,new); d['ess_text']=new[p:len(new)-s] if s else new[p:]; res.append(d)
    def add_whole(method,f,new,raw=None,scaffold=0):
        res.append(dict(method=method,file=f,kind='whole',new=len(new),ess_new=len(new),restated_new=0,restated_old=0,deleted=0,raw=raw if raw is not None else len(new),ess_text=new,scaffold=scaffold))
    if tool=='edit':
        f=args.get('path')
        edits=args.get('edits') or [dict(oldText=args.get('oldText',''),newText=args.get('newText',''))]
        for e in edits: add_pair('pi-edit',f,e.get('oldText',''),e.get('newText',''))
    elif tool=='write':
        add_whole('pi-write',args.get('path'),args.get('content',''))
    elif tool=='codemode':
        code=args.get('code') or cmd
        ops,com,litchars,lits,used=js_analyze(code)
        for o in ops:
            # path: nearest path: literal before
            pos=None
            if o['method'] in('cm-edit','cm-write'):
                pass
            fp=None
            if 'pos' in o:
                pv0={}
                for mm in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*(['\"`])([^'\"`]+)",code): pv0[mm.group(1)]=mm.group(3)
                for mm in re.finditer(r"tools\.(edit|write)\s*\(\s*\{\s*path\s*:\s*([^,}]+)",code):
                    if mm.start()<o['pos']:
                        q=mm.group(2).strip(); fp=q.strip("'\"`") if q[0] in "'\"`" else pv0.get(q,q)
            if 'pair' in o: add_pair(o['method'],fp,*o['pair'],raw=o['raw'])
            elif 'new' in o: add_whole(o['method'],fp,o['new'],raw=o['raw'])
            elif o['method'].endswith('-dyn'): res.append(dict(method=o['method'],file=None,kind='dyn',new=0,ess_new=0,restated_new=0,restated_old=0,deleted=0,raw=0,ess_text='',scaffold=0))
            elif o['method']=='cm-bash':
                for b in bash_ops(o['cmd']): b['method']='cm-'+b['method']; res.append(b)
        # attach paths for cm-edit/cm-write in order
        paths=re.findall(r"tools\.(edit|write)\s*\(\s*\{\s*path\s*:\s*([^,}]+)",code)
        pv={}
        for m in re.finditer(r"(?:const|let|var)\s+(\w+)\s*=\s*(['\"`])([^'\"`]+)\2",code): pv[m.group(1)]=m.group(3)
        pl=[]
        for kind,p in paths:
            p=p.strip(); p=p.strip('\'"`') if p[0] in '\'"`' else pv.get(p,p)
            pl.append((kind,p))
        ups=sorted(set(p for _,p in pl))
        for o in res:
            if o['method'] in('cm-edit','cm-write') and o.get('file') is None and len(ups)==1: o['file']=ups[0]
            elif o['method'] in('cm-edit','cm-write') and o.get('file') is None and ups: o['file']='MULTI:'+'|'.join(ups)
        it=iter(pl); last=None
        # assign: each tools.edit call may hold multiple pairs; assign sequentially by literal position
        cm_calls=[(m.start(),m.group(1)) for m in re.finditer(r"tools\.(edit|write)\s*\(",code)]
        k=0
        for o in res:
            pass
        # better: positional
        if pl:
            pairs_pos=[]
        res_extra=dict(js_comments=com,js_lits=litchars)
        for o in res: o.setdefault('js_comments',0)
        if res: res[0]['js_comments']=com
    elif tool=='bash':
        res+=bash_ops(cmd)
    return res

def bash_ops(cmd):
    out=[]
    ops,skel,hds=bash_analyze(cmd)
    for o in ops:
        m=o['method']
        if m in('sh-heredoc','sh-append','sh-echo'):
            out.append(dict(method=m,file=o.get('file'),kind='whole' if m!='sh-echo' else 'small',new=len(o['new']),ess_new=len(o['new']),restated_new=0,restated_old=0,deleted=0,raw=o['body'],ess_text=o['new'],scaffold=0 if m!='sh-echo' else o['body']-len(o['new'])))
        elif m=='sh-patch':
            out.append(dict(method=m,file=None,kind='patch',new=o['new_ess'],ess_new=o['new_ess'],restated_new=0,restated_old=o['restated_old'],deleted=o['deleted'],raw=o['body'],ess_text='',scaffold=o['scaffold']))
        elif m in('sh-py','sh-py-c','sh-node'):
            if m=='sh-node':
                if not re.search(r"writeFileSync|writeFile\(",o['src']): continue
                jo,com,litchars,lits,used=js_analyze(o['src'])
                pc=0
                for j in jo:
                    if 'pair' in j:
                        d=pair(*j['pair']);d.update(method='sh-node-replace',file=None,kind='pair',raw=j['raw'],ess_text='');out.append(d);pc+=j['raw']
                big=sum(len(l[3]) for k,l in enumerate(lits) if k not in used and len(l[3])>=60)
                out.append(dict(method='sh-node-write',file=None,kind='script',new=big,ess_new=big,restated_new=0,restated_old=0,deleted=0,raw=o['body']-pc,ess_text='',scaffold=o['body']-pc-big-com,comments=com))
                continue
            a=py_analyze(o['src'])
            if not a['writes']:
                out.append(dict(method='py-nowrite',file=None,kind='none',raw=o['body'],new=0,ess_new=0,restated_new=0,restated_old=0,deleted=0,ess_text='',scaffold=0))
                continue
            tg=py_targets(o['src']); f=tg[0] if tg else next((x for x in a['files'] if not x.startswith('/dev')),None)
            pc=0
            for old,new in a['pairs']:
                d=pair(old,new); p,s=affix(old,new); d.update(method='sh-py-replace',file=f,kind='pair',oldtext=old,raw=len(old)+len(new),ess_text=new[p:len(new)-s] if s else new[p:]); out.append(d); pc+=len(old)+len(new)
            meth='sh-py-replace' if a['pairs'] else 'sh-py-write'
            out.append(dict(targets=tg,method=meth if not a['pairs'] else 'sh-py-replace',file=f,kind='script' if a['pairs'] else 'pywrite',new=a['newlit'],ess_new=a['newlit'],restated_new=0,restated_old=0,deleted=0,raw=o['body']-pc,ess_text=a['newtext'],scaffold=max(0,o['body']-pc-a['newlit']-a['comments']),comments=a['comments'],asserts=a['asserts'],pyok=a['ok'],script=True))
        elif m in('sh-sed','sh-perl'):
            t=o['text']; old=new=0
            for mm in re.finditer(r"s([/|#,@])((?:\\.|(?!\1).)*)\1((?:\\.|(?!\1).)*)\1",t):
                old+=len(mm.group(2)); new+=len(mm.group(3))
            # file = last token
            toks=t.split(); f=toks[-1].strip('\'"') if toks else None
            out.append(dict(method=m,file=f,kind='sed',new=new,ess_new=new,restated_new=0,restated_old=old,deleted=0,raw=o['body'],ess_text='',scaffold=o['body']-old-new))
        elif m=='sh-heredoc-other':
            out.append(dict(method='heredoc-other',file=None,kind='none',raw=o['body'],new=0,ess_new=0,restated_new=0,restated_old=0,deleted=0,ess_text='',scaffold=0,header=o['header']))
    return out

if __name__=='__main__':
    calls_out=open(OUT+'calls.jsonl','w'); n=0
    q=db.execute("select c.run,c.turn,c.idx,c.tool,c.cmd,c.args_json,c.arg_chars,c.result,c.result_chars,c.is_error,c.exit_code from calls c join runs r on r.id=c.run where r.source in ('swe-rebench','shellbench') order by c.run,c.turn,c.idx")
    for run,turn,idx,tool,cmd,aj,ac,result,rc,err,ec in q:
        R=runs[run]; args=json.loads(aj)
        ops=ops_for_call(tool,args,cmd)
        if run!=globals().get('_cur'): _cur=run; known={}; written=set()
        for o in ops:
            f=o.get('file') or ''
            o['ess_comments']=comment_chars(o.get('ess_text',''),f)
            o['ess_head']=(o.get('ess_text') or '')[:200]
            if o.get('kind')=='whole' and f and o['method'].endswith(('heredoc','pi-write','cm-write')):
                key=f.split('/')[-1]
                if key in known:
                    a=known[key].split(chr(10)); b=o['ess_text'].split(chr(10))
                    sm=difflib.SequenceMatcher(None,a,b,autojunk=False); ch=0
                    for tag,i1,i2,j1,j2 in sm.get_opcodes():
                        if tag in('replace','insert'): ch+=sum(len(x)+1 for x in b[j1:j2])
                    o['rewrite']='written'; o['restated_new']=o['new']-ch; o['ess_new']=ch
                known[key]=o['ess_text']
        T=nturns[run]; later=max(0,T-turn-2); has_next=1 if turn<T-1 else 0
        P=PRICE[R['model']]
        mult_arg=(P['out']+has_next*P['cw']+later*P['cr'])/1e6
        mult_res=(has_next*P['cw']+later*P['cr'])/1e6
        rec=dict(run=run,turn=turn,idx=idx,tool=tool,model=R['model'],arm=R['arm'],source=R['source'],task=R['task'],status=R['status'],exp=R['exp'],
                 arg_chars=ac,raw_chars=rawlen(args),result_chars=rc,is_error=err,exit_code=ec,mult_arg=mult_arg,mult_res=mult_res,
                 ops=[{k:v for k,v in o.items() if k not in('ess_text','newtext','oldtext')} for o in ops],
                 cmd=cmd if tool!='edit' and tool!='write' else '', path=args.get('path') if tool in('edit','write','read') else None,
                 result=result[:3000]+('\n...'+result[-1500:] if len(result)>4500 else result[3000:]))
        calls_out.write(json.dumps(rec)+'\n'); n+=1
    print(n)
