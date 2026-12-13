import sys;sys.path.insert(0,'.')
from phases import *
def callcosts(rid):
    """list of (turn_i, call dict, cost) incl. thinking/text of the turn split over calls"""
    seg,pre=segcost(rid); out=[]
    m=runs[rid]['model']; p=P[m]
    for i,t in enumerate(T[rid]):
        cl=C.get((rid,t['idx']),[])
        if not cl: continue
        w=[(c['args'] and len(c['args']) or 0)+(c['rc'] or 0)+50 for c in cl]
        s=sum(w)
        for c,x in zip(cl,w): out.append((i,c,seg[i]*x/s))
    return out,seg,pre
def vcat(c,src):
    cmd=c['cmd'] or ''; k=call_kind(c,src)
    if k=='edit_test': return 'test_write'
    if k in('edit_src',): 
        if '.changeset' in cmd or 'CHANGELOG' in cmd: return 'changelog'
        return 'src_edit'
    if re.search(r"git stash",cmd): return 'stash_verify'
    if k=='test':
        if re.search(r"\b(lint|oxlint|eslint|fmt|ruff|clippy|checkstyle|spotless|prettier|oxfmt)\b",cmd) and not re.search(r"\b(pytest|vitest|jest|go test|cargo test|mvn[^|]*test|gradle[^|]*test)\b",cmd): return 'lint_build'
        if re.search(r"\b(build|tsc|compile|vet)\b",cmd) and not re.search(r"test",cmd): return 'lint_build'
        return 'test_run'
    if re.search(r"git (diff|status|show)",cmd): return 'diff_status'
    if k in ('run',): return 'run'
    if k.startswith('edit'): return k
    return 'look'
if __name__=='__main__':
  for m in ['opus','sonnet']:
    for arm in ['candidate','default','codemode']:
        agg=collections.Counter(); tot=0
        for rid in runs:
            R=runs[rid]
            if R['source']!='swe-rebench' or R['model']!=m or R['arm']!=arm: continue
            cc,seg,pre=callcosts(rid); tot+=sum(seg)+pre
            kinds=[tk(k) for k in turn_kinds(rid)]
            e=[i for i,k in enumerate(kinds) if k=='edit_src']
            f=e[0] if e else 10**9
            for i,c,x in cc:
                if i>f: agg[vcat(c,'swe-rebench')]+=x
                else: agg['pre_'+('look')]+=x
        print(m,arm,' '.join('%s %.1f%%'%(k,100*v/tot) for k,v in sorted(agg.items(),key=lambda kv:-kv[1])))
