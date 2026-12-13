import sys;sys.path.insert(0,'.')
from load import *
CPT={'swe-rebench':2.6,'shellbench':2.25}
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    for arm in ['candidate','default','codemode']:
      tot=0; save=0; n_calls=0
      for r in runs:
        R=runs[r]
        if R['source']!=src or R['model']!=m or R['arm']!=arm: continue
        tot+=R['cost']; p=P[m]; n=len(T[r]); args=''
        for i,t in enumerate(T[r]):
            cl=C.get((r,t['idx']),[])
            for c in cl: args+='\n'+(c['cmd'] or c['args'] or '')
            for c in cl:
                L=(c['res'] or '').split('\n'); chars=0
                for x in L:
                    s=x.strip()
                    if len(s)>=25 and s in args: chars+=len(x)+1
                if chars>=300:
                    n_calls+=1
                    save+=chars/CPT[src]*(p['w']+p['r']*max(0,n-i-2))/1e6
      print(src,m,arm,'result lines (>=25ch) echoing the model\'s own args, calls with >=300 such chars: %d; value %.2f%%'%(n_calls,100*save/tot))
