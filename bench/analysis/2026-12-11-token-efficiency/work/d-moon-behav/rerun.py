import sys;sys.path.insert(0,'.')
from callcost import *
# identical command re-run: same cmd string (after strip) earlier in run; result identical or near; cost of result part only
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    tot=0; same=0; samecmd=0; n=0; nsame=0
    for r in runs:
        if runs[r]['source']!=src or runs[r]['model']!=m or runs[r]['arm']!='candidate': continue
        cc,seg,pre=callcosts(r); tot+=sum(seg)+pre
        seen={}
        for i,c,x in cc:
            k=(c['cmd'] or '').strip()
            if not k: continue
            if k in seen:
                samecmd+=x; n+=1
                if seen[k]==(c['res'] or ''): same+=x; nsame+=1
            seen[k]=c['res'] or ''
    print(src,m,'identical cmd re-run calls %d cost %.2f%%; identical output %d cost %.2f%%'%(n,100*samecmd/tot,nsame,100*same/tot))
