import json,collections,re,sqlite3,tarfile,os,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from fails2 import edit_fail
W='D:/Projects/epsilon/.audit/edge3/work/edits/'
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
C=[json.loads(l) for l in open(W+'calls.jsonl')]
R={r[0]:dict(model=r[1],arm=r[2],source=r[3],status=r[4],cost=r[5],turns=r[6],trial=r[7],task=r[8]) for r in db.execute("select id,model,arm,source,status,cost,turns,trial_dir,task from runs where source in('swe-rebench','shellbench')")}
T={(r[0],r[1]):dict(cost=r[2],c_output=r[3],c_read=r[4],c_write=r[5],ncalls=r[6],output=r[7]) for r in db.execute("select run,idx,cost,c_output,c_read,c_write,n_calls,output from turns")}
NON=('nowrite','other','-dyn')
ACPT=2.45
def real_ops(c): return [o for o in c['ops'] if not o['method'].endswith(NON)]
def is_edit(c): return bool(real_ops(c))
G=lambda c:(c['model'],c['source'],c['arm'])
armcost=collections.Counter(); nruns=collections.Counter()
for rid,r in R.items(): armcost[(r['model'],r['source'],r['arm'])]+=r['cost']; nruns[(r['model'],r['source'],r['arm'])]+=1
def fam(m):
    m=m.replace('cm-sh-','sh-')
    return {'pi-edit':'pi-edit','pi-write':'pi-write','cm-edit':'cm-edit','cm-write':'cm-write','cm-jsreplace':'cm-js-replace','cm-fs':'cm-write',
            'sh-heredoc':'heredoc/tee','sh-append':'heredoc/tee','sh-echo':'echo>','sh-py-replace':'py-replace','sh-py-write':'py-write',
            'sh-sed':'sed/perl -i','sh-perl':'sed/perl -i','sh-patch':'patch','sh-node-replace':'node','sh-node-write':'node'}.get(m,m)
# per call: dominant method family = family with max raw
def callfam(c):
    agg=collections.Counter()
    for o in real_ops(c): agg[fam(o['method'])]+=max(1,o.get('raw',0))
    if c['tool']=='codemode' and not agg: return None
    return agg.most_common(1)[0][0] if agg else None
out=collections.defaultdict(lambda:collections.Counter())
for c in C:
    if not is_edit(c): continue
    g=G(c); f=callfam(c); A=out[g]
    tok=c['arg_chars']/ACPT; d_out=tok*{'opus':20,'sonnet':10}[c['model']]/1e6; d_all=tok*c['mult_arg']
    for key in ('ALL',f):
        A[key+'|calls']+=1; A[key+'|chars']+=c['arg_chars']; A[key+'|tok']+=tok; A[key+'|$out']+=d_out; A[key+'|$all']+=d_all
    # components (raw chars), scaled to $all by per-char multiplier
    m=c['mult_arg']/ACPT
    comp=collections.Counter()
    for o in real_ops(c):
        k=o.get('kind')
        if k in('script','pywrite'):
            comp['new']+=o.get('ess_new',0); comp['scaffold']+=o.get('scaffold',0); comp['scaffold_comments']+=o.get('comments',0)
            comp['new_comments']+=o.get('ess_comments',0)
        else:
            comp['new']+=o.get('ess_new',0)-o.get('ess_comments',0); comp['new_comments']+=o.get('ess_comments',0)
            comp['restated_old']+=o.get('restated_old',0); comp['restated_new']+=o.get('restated_new',0); comp['deleted']+=o.get('deleted',0)
            comp['scaffold']+=o.get('scaffold',0) or 0
    # adjust 'new' for script: subtract comments counted in ess
    comp['new']-=sum(o.get('ess_comments',0) for o in real_ops(c) if o.get('kind') in('script','pywrite'))
    edit_raw=sum(comp.values())
    comp['json_overhead']=c['arg_chars']-c['raw_chars']
    comp['rest_of_call']=max(0,c['raw_chars']-edit_raw)
    for k,v in comp.items(): A['C:'+k]+=v; A['C$:'+k]+=v*m
json.dump({'|'.join(k):v for k,v in out.items()},open(W+'edit_summary.json','w'))
def pct(x,g): return 100*x/armcost[g]
if __name__=='__main__':
  for g in sorted(out):
    A=out[g]; n=nruns[g]
    print('\n==',g,'runs',n,'arm $ %.2f'%armcost[g],'edit calls %d (%.1f/run) chars %d tok/run %.0f  $out/run %.4f (%.1f%%)  $all/run %.4f (%.1f%%)'%(A['ALL|calls'],A['ALL|calls']/n,A['ALL|chars'],A['ALL|tok']/n,A['ALL|$out']/n,pct(A['ALL|$out'],g),A['ALL|$all']/n,pct(A['ALL|$all'],g)))
    fams=sorted({k.split('|')[0] for k in A if '|' in k and not k.startswith('ALL')},key=lambda f:-A[f+'|$all'])
    for f in fams: print('   %-14s calls %3d chars %7d tok %7.0f $out %.3f $all %.3f (%.1f%% of arm)'%(f,A[f+'|calls'],A[f+'|chars'],A[f+'|tok'],A[f+'|$out'],A[f+'|$all'],pct(A[f+'|$all'],g)))
    tot=sum(v for k,v in A.items() if k.startswith('C:'))
    print('   components: '+'  '.join('%s %d (%.0f%%, $all %.1f%% of arm)'%(k[2:],v,100*v/tot,pct(A['C$:'+k[2:]],g)) for k,v in sorted(A.items(),key=lambda x:-x[1]) if k.startswith('C:')))
