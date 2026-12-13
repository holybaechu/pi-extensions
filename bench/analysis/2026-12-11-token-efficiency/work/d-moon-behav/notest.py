import sys;sys.path.insert(0,'.')
from callcost import *
import statistics as st
for m in ['opus','sonnet']:
  print('==',m)
  for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']=='swe-rebench'}):
    line=[]
    for rid in sorted([r for r in runs if runs[r]['task']==task and runs[r]['model']==m],key=lambda r:runs[r]['arm']):
        cc,seg,pre=callcosts(rid); tot=sum(seg)+pre
        kinds=[tk(k) for k in turn_kinds(rid)]
        e=[i for i,k in enumerate(kinds) if k=='edit_src']; f=e[0] if e else 10**9
        after=sum(x for i,c,x in cc if i>f)
        tw=sum(x for i,c,x in cc if vcat(c,'swe-rebench')=='test_write')
        anytest=any(call_kind(c,'swe-rebench')=='edit_test' or 'tools.write' in (c['cmd'] or '') and re.search(r"test",c['cmd'] or '',re.I) for i,c,x in cc)
        line.append('%d%s%s%s $%.3f aft$%.3f(%d%%)'%(rid,runs[rid]['arm'][:2],'T' if anytest else '-','+' if runs[rid]['status']=='solved' else 'x',tot,after,100*after/tot))
    print(task[:16].ljust(16),' | '.join(line))
