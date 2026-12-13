import sys;sys.path.insert(0,'.')
from replay import *
for src,main in [('shellbench','edit_out'),('swe-rebench','edit_src')]:
  for m in ['opus','sonnet']:
    for arm in ['candidate','default','codemode']:
      base=0; extra=0; nruns=0; nm=0
      for r in runs:
        if runs[r]['source']!=src or runs[r]['model']!=m or runs[r]['arm']!=arm: continue
        kinds=[tk(k) for k in turn_kinds(r)]; x=replay(r,set()); base+=x
        e=[i for i,k in enumerate(kinds) if k==main]
        nruns+=1
        if len(e)>1:
            nm+=1
            # value of everything between first and last main write (excluding first write): turns e[0]+1..e[-1]
            extra+=x-replay(r,set(range(e[0]+1,e[-1]+1)))
      print(src,m,arm,'runs with >1 %s turn: %d/%d; cost from first to last write (excl first) %.1f%%'%(main,nm,nruns,100*extra/base))
