import json,collections,re,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from analyze import C,R,T,real_ops,is_edit,armcost,nruns,callfam
from parse import heredocs
TEST=re.compile(r"(mvn|gradle|pytest|go\s+(test|build|vet)|cargo\s+(test|build|check)|npm\s+(run|test)|npx|pnpm|yarn|make\b|tsc\b|javac|uv\s+run|python3?\s+-m\s+(pytest|unittest|py_compile)|vitest|jest|py_compile|ruff|tox)")
RD=re.compile(r"(^|[\s;&|(])(cat|sed\s+-n|head|tail|nl|grep|awk|less|wc|diff)\b")
byrun=collections.defaultdict(list)
for c in C: byrun[c['run']].append(c)
def files_of(c): return {str(o.get('file') or '').strip('\'"').split('/')[-1] for o in real_ops(c) if o.get('file')} - {''}
def skel(c):
    if c['tool']!='bash': return c['cmd'] or ''
    return heredocs(c['cmd'])[1]
def classify(n,F):
    if n is None: return 'end'
    cmd=n['cmd'] or ''; s=skel(n) if n['tool']=='bash' else cmd
    if n['tool']=='read': return 'reread' if str(n.get('path') or '').split('/')[-1] in F else 'read-other'
    if is_edit(n): return 'edit-again' if files_of(n)&F else 'edit-other'
    if re.search(r"git\s+(--no-pager\s+)?diff(?!\s+--stat)",s): return 'git-diff'
    if re.search(r"git\s+(--no-pager\s+)?diff\s+--stat|git\s+status",s): return 'git-stat'
    if TEST.search(s): return 'test/build'
    if RD.search(s) and any(f in s for f in F): return 'reread'
    if n['tool']=='codemode' and re.search(r"tools\.read",s) and any(f in s for f in F): return 'reread'
    return 'other'
INCALL=re.compile(r"git\s+(--no-pager\s+)?diff|(^|[\s;&|(])(grep|sed\s+-n|cat\s+-n|nl|head|tail)\b|git\s+status")
res=collections.defaultdict(collections.Counter); ex=collections.defaultdict(list)
for run,cs in byrun.items():
    r=R[run]; g=(r['model'],r['source'],r['arm'])
    for i,c in enumerate(cs):
        if not is_edit(c): continue
        F=files_of(c); n=cs[i+1] if i+1<len(cs) else None
        k=classify(n,F); A=res[g]; A['edits']+=1; A['next:'+k]+=1
        # in-call verification: shell parts after edit
        s=skel(c) if c['tool']=='bash' else ''
        if c['tool']=='bash':
            tail=s
            if INCALL.search(tail): A['incall_verify']+=1; A['incall_res_chars']+=c['result_chars']; A['incall_$']+=c['result_chars']/2.4*c['mult_res']
        A['edit_res_chars']+=c['result_chars']; A['edit_res_$']+=c['result_chars']/2.4*c['mult_res']
        if k in('reread','git-diff') and n:
            alone=n['turn']!=c['turn'] and T[(run,n['turn'])]['ncalls']==1
            argc=n['arg_chars']/2.45*(n['mult_arg']-{'opus':20,'sonnet':10}[r['model']]/1e6)
            rc=n['result_chars']/2.4*n['mult_res']
            tt=T[(run,n['turn'])]
            cost=rc+argc+((tt['c_output']+tt['c_read']) if alone else n['arg_chars']/2.45*{'opus':20,'sonnet':10}[r['model']]/1e6)
            A['ver_'+k]+=1; A['ver_$']+=cost; A['ver_alone']+=alone; A['ver_res_chars']+=n['result_chars']
            ex[g].append((run,c['turn'],n['turn'],k,alone,round(cost,4),(n['cmd'] or n.get('path') or '')[:120].replace('\n','\n')))
if __name__=='__main__':
    for g in sorted(res):
        A=res[g]; n=nruns[g]
        nx={k[5:]:v for k,v in A.items() if k.startswith('next:')}
        print(g,'edits',A['edits'],'next:',dict(sorted(nx.items(),key=lambda x:-x[1])))
        print('   separate verify (reread+git-diff) %d (%.0f%%), alone-in-turn %d, $ %.3f = %.2f%% of arm; in-call verify %d (%.0f%%) res chars %d $ %.3f = %.2f%%; all edit-call results $ %.3f = %.2f%%'%(
            A['ver_reread']+A['ver_git-diff'],100*(A['ver_reread']+A['ver_git-diff'])/A['edits'],A['ver_alone'],A['ver_$'],100*A['ver_$']/armcost[g],A['incall_verify'],100*A['incall_verify']/A['edits'],A['incall_res_chars'],A['incall_$'],100*A['incall_$']/armcost[g],A['edit_res_$'],100*A['edit_res_$']/armcost[g]))
    if len(sys.argv)>1:
        import random; random.seed(1)
        for g in ex:
            if g[2]=='candidate':
                for e in random.sample(ex[g],min(5,len(ex[g]))): print(g,e)
