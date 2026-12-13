import sys;sys.path.insert(0,'.')
from callcost import *
import statistics as st
def fclass(c):
    cmd=(c['cmd'] or c['args'] or '')
    cmd=re.sub(r"^\s*cd [^;&]+(&&|;)\s*","",cmd)
    if c['tool']=='read': return 'read'
    if re.match(r"(find|ls|tree)\b",cmd): return 'list'
    if re.match(r"(grep|rg|git grep)\b",cmd): return 'grep'
    if re.match(r"(cat|sed|head|nl)\b",cmd): return 'cat'
    if c['tool']=='codemode': return 'code'
    return cmd.split()[0][:8] if cmd.split() else '?'
for src in ['swe-rebench','shellbench']:
  for m in ['opus','sonnet']:
    gap2=0; gapall=0; n=0; same=0
    for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']==src}):
        rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m]
        sol=[r for r in rs if runs[r]['status']=='solved']
        if not sol: continue
        ch=min(sol,key=lambda r:runs[r]['cost'])
        cand=[r for r in rs if runs[r]['arm']=='candidate']
        s_ch,_=segcost(ch)
        f2=lambda r: sum(segcost(r)[0][:2])
        for r in cand:
            gap2+=f2(r)-f2(ch); gapall+=runs[r]['cost']-runs[ch]['cost']; n+=1
    print(src,m,'first-2-turn seg gap / total gap = %.3f/%.3f = %.0f%%'%(gap2,gapall,100*gap2/gapall))
    # first command class distribution, cand vs all
    cnt=collections.Counter()
    for r in runs:
        if runs[r]['source']==src and runs[r]['model']==m and runs[r]['arm']=='candidate':
            cl=C.get((r,T[r][0]['idx']),[])
            cnt[tuple(fclass(c) for c in cl)]+=1
    print('   first-call classes:',cnt.most_common(6))
