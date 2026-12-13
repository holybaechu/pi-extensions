import sys;sys.path.insert(0,'.')
from phases import *
# Opus/Sonnet SWE: after FIRST src edit, classify every turn segment; also detect re-runs of identical test commands, git diff/status
for m in ['opus','sonnet']:
  for arm in ['candidate','default','codemode']:
    agg=collections.Counter(); tot=0; n=0; extra=collections.Counter()
    for rid in runs:
        R=runs[rid]
        if R['source']!='swe-rebench' or R['model']!=m or R['arm']!=arm: continue
        n+=1
        seg,pre=segcost(rid); tot+=sum(seg)+pre
        ks=turn_kinds(rid); kinds=[tk(k) for k in ks]
        e=[i for i,k in enumerate(kinds) if k=='edit_src']
        if not e: continue
        f,l=e[0],e[-1]
        seen=set()
        for i in range(len(kinds)):
            k=kinds[i]
            if i>l and k!='final':
                agg['post_'+k]+=seg[i]
            if i>f and k=='edit_test': agg['aft1_edit_test']+=seg[i]
            if i>f and k=='test': agg['aft1_test']+=seg[i]
            cmds=' '.join((c['cmd'] or '') for c in C.get((rid,T[rid][i]['idx']),[]))
            if i>f and re.search(r"git (diff|status)",cmds): agg['aft1_gitdiffstatus_turn']+=seg[i]; extra['gitdiff']+=1
        # test-run repetition after last src edit
    print(m,arm,'n',n,' '.join('%s %.1f%%'%(k,100*v/tot) for k,v in sorted(agg.items())),dict(extra))
