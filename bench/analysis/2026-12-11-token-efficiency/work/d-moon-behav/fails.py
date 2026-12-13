import sys;sys.path.insert(0,'.')
from callcost import *
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    tot=0; agg=collections.Counter(); ex=collections.defaultdict(list)
    for r in runs:
        if runs[r]['source']!=src or runs[r]['model']!=m or runs[r]['arm']!='candidate': continue
        cc,seg,pre=callcosts(r); tot+=sum(seg)+pre
        for i,c,x in cc:
            res=c['res'] or ''
            if c['exit'] not in (None,0) or c['err']:
                k=vcat(c,src)
                why='other'
                if re.search(r"command not found|No such file or directory|not installed|No module named",res): why='missing'
                elif re.search(r"release version|toolchain|offline|Could not resolve|could not find artifact|JAVA_HOME|unsupported class file|Unsupported",res,re.I): why='env'
                elif re.search(r"error\[|error:|Error:|FAIL|Traceback|AssertionError|BUILD FAILURE|\bfailed\b",res): why='fail'
                agg[(k,why)]+=x; ex[(k,why)].append(r)
    print(src,m,'nonzero-exit call cost %.1f%%'%(100*sum(agg.values())/tot))
    for k,v in sorted(agg.items(),key=lambda kv:-kv[1])[:8]: print('   ',k,'%.1f%%'%(100*v/tot),'n=%d'%len(ex[k]),sorted(set(ex[k]))[:8])
