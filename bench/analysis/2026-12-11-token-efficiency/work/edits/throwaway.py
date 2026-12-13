import json,collections,re,sys,os
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from analyze import C,R,real_ops,is_edit,armcost,nruns
capc={}
def cap(run):
    if run in capc: return capc[run]
    p=R[run]['trial']+'/verifier/capture.json'; s=set()
    if os.path.exists(p):
        j=json.load(open(p)); s={x.split('/')[-1] for x in j.get('added',[])+j.get('modified',[])}
    capc[run]=s; return s
agg=collections.defaultdict(collections.Counter); lst=collections.Counter()
for c in C:
    if not is_edit(c): continue
    r=R[c['run']]; g=(r['model'],r['source'],r['arm'])
    ops=real_ops(c); tot=sum(max(1,o.get('raw',0)) for o in ops); call_d=c['arg_chars']/2.45*c['mult_arg']
    for o in ops:
        f=str(o.get('file') or '').strip('\'"'); tg=o.get('targets') or ([f] if f else [])
        b=f.split('/')[-1]
        if r['source']=='shellbench':
            cs=cap(c['run'])
            if any(str(t).split('/')[-1] in cs for t in tg) or b in cs: k='answer'
            elif any(str(t).startswith('/tmp') for t in tg) or f.startswith('/tmp'): k='tmp/scratch'
            elif not f: k='unknown'
            else: k='other-file'
        else:
            if f.startswith('/tmp') or re.search(r'(^|/)(repro|reproduce|debug|scratch|tmp_|check_)',f): k='tmp/scratch'
            elif re.search(r'(^|/)(tests?|__tests__|spec)(/|$)|Test\.java$|_test\.(go|py|rs)$|test_\w+\.py$|\.spec\.ts$|\.test\.ts$|tests?\.rs$',f): k='test-file'
            elif re.search(r'\.changeset|CHANGELOG|\.md$',f): k='docs/changeset'
            elif not f: k='unknown'
            else: k='source'
        d=call_d*max(1,o.get('raw',0))/tot
        agg[g][k+'|$']+=d; agg[g][k+'|n']+=1; agg[g][k+'|chars']+=o.get('raw',0)
        if k in('other-file','unknown','tmp/scratch'): lst[(r['source'],k,f[-50:])]+=1
for g in sorted(agg):
    A=agg[g]; ks=sorted({k.split('|')[0] for k in A},key=lambda k:-A[k+'|$'])
    print(g,'; '.join('%s ops=%d chars=%d $=%.3f (%.2f%%)'%(k,A[k+'|n'],A[k+'|chars'],A[k+'|$'],100*A[k+'|$']/armcost[g]) for k in ks))
if len(sys.argv)>1:
    for k,v in lst.most_common(60): print(v,k)
