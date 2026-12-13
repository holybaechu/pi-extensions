import sys;sys.path.insert(0,'.')
from replay import *
# after the last src edit (SWE) / last deliverable write (SB): classify calls; replay-removal of (a) diff/status-only turns (b) test re-runs beyond first after last edit (c) all post-last-edit tool turns
for src in ['swe-rebench','shellbench']:
  main='edit_src' if src=='swe-rebench' else 'edit_out'
  for m in ['opus','sonnet']:
    for arm in ['candidate','default','codemode']:
      agg=collections.Counter(); base=0; nr=0
      for r in runs:
        if runs[r]['source']!=src or runs[r]['model']!=m or runs[r]['arm']!=arm: continue
        kinds=[tk(k) for k in turn_kinds(r)]
        b=replay(r,set()); base+=b
        e=[i for i,k in enumerate(kinds) if k==main]
        if not e: continue
        l=e[-1]
        post=[i for i in range(l+1,len(kinds)) if kinds[i]!='final']
        cats={i:[vcat(c,src) for c in C.get((r,T[r][i]['idx']),[])] for i in post}
        ds={i for i in post if all(x=='diff_status' for x in cats[i])}
        tr=[i for i in post if 'test_run' in cats[i] or 'lint_build' in cats[i]]
        agg['diffstatus']+=b-replay(r,ds)
        agg['test_reruns']+=b-replay(r,set(tr[1:]))
        agg['all_post']+=b-replay(r,set(post))
        agg['post_no_testwrite']+=b-replay(r,{i for i in post if 'test_write' not in cats[i]})
        nr+=1
      print(src,m,arm,' '.join('%s %.1f%%'%(k,100*v/base) for k,v in agg.items()))
