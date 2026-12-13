import sys;sys.path.insert(0,'.')
from phases import *
import statistics as st
LIST=re.compile(r"(^|[;&|]\s*)(find|ls|tree)\b")
for m in ['opus','sonnet']:
    zc=collections.defaultdict(list); later=collections.defaultdict(list); sol=collections.Counter(); cnt=collections.Counter()
    for task in {runs[r]['task'] for r in runs if runs[r]['source']=='shellbench'}:
        rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m and runs[r]['arm']!='codemode']
        costs=[runs[r]['cost'] for r in rs]; mu=st.mean(costs); sd=st.pstdev(costs) or 1
        for r in rs:
            c0=C.get((r,T[r][0]['idx']),[])
            cmd=' '.join(c['cmd'] or '' for c in c0); res=''.join(c['res'] or '' for c in c0)
            hm=re.search(r"head -(?:n\s*)?(\d+)",cmd)
            nl=res.count('\n')
            cut= bool(hm) and nl>=int(hm.group(1))-2
            # later listing calls
            nlist=sum(1 for t in T[r][1:] for c in C.get((r,t['idx']),[]) if c['tool']=='bash' and LIST.search(re.sub(r"^\s*cd [^;&]+(&&|;)\s*","",c['cmd'] or '')) and not re.search(r"\bcat\b|sed -n",c['cmd'] or ''))
            k='selfcut' if cut else 'complete'
            zc[k].append((runs[r]['cost']-mu)/sd); later[k].append(nlist); cnt[k]+=1; sol[k]+=runs[r]['status']=='solved'
    for k in zc: print(m,k,'n=%d solved %d mean z(cost) %.2f later listing calls/run %.2f'%(cnt[k],sol[k],st.mean(zc[k]),st.mean(later[k])))
