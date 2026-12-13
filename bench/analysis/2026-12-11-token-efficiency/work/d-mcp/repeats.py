# Whole-segment and row-level repeats within a run: what they are, and what a reference would save.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from seg import *
def ktype(sg):
    l=sg.split('\n')
    if l[0].startswith('error'): return 'error'
    if 'files|fromjson' in sg: return 'drive_canned'
    if 'rows' in sg.split('\n',2)[1] if len(l)>1 else False: return 'sheet_rows'
    return 'other:'+(l[1][:25] if len(l)>1 else l[0][:25])
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    by=collections.Counter(); n=collections.Counter(); samecall=0; rowrep=0; afterwrite=0
    for r in R:
        T,C=attrib(r); seen={}; rows=set()
        for x in C:
            u=x['tpc']*x['unit']; S,_=segments(x['result'])
            for sg in S:
                key=sg.strip()
                if len(key)>40 and key in seen:
                    k=ktype(sg); by[k]+=(len(sg)+1)*u; n[k]+=1
                    if seen[key]==x['id'] if 'id' in x else False: samecall+=1
                seen.setdefault(key,(x['turn'],x['idx']))
                # row-level: indented table rows >=25 chars
                for l in sg.split('\n'):
                    if l.startswith('  ') and len(l)>=25 and ',' in l and ':' not in l.split(',')[0]:
                        if l in rows: rowrep+=(len(l)+1)*u
                        rows.add(l)
    print('==',model)
    for k,v in by.most_common(12): print('  %-40s n=%4d %.2f%%'%(k,n[k],100*v/tot))
    print('  repeated table rows (incl. inside repeated segs) %.2f%%'%(100*rowrep/tot))
