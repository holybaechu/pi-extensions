import json,collections,re,sys
sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/edits')
from verify import *
agg=collections.defaultdict(collections.Counter)
for c in C:
    if not is_edit(c) or c['tool']!='bash': continue
    r=R[c['run']]; g=(r['model'],r['source'],r['arm']); s=skel(c)
    if TEST.search(s): k='test/build'
    elif re.search(r"git\s+(--no-pager\s+)?diff(?!\s+--stat)",s): k='git-diff'
    elif re.search(r"git\s+diff\s+--stat|git\s+status",s): k='git-stat'
    elif re.search(r"(^|[\s;&|(])(grep|sed\s+-n|cat|nl|head|tail|awk)\b",s): k='grep/view'
    elif any(o.get('kind') in('script','pywrite') for o in real_ops(c)) and c['result_chars']>0: k='script-print'
    else: k='none'
    A=agg[g]; A[k+'|n']+=1; A[k+'|chars']+=c['result_chars']; A[k+'|$']+=c['result_chars']/2.4*c['mult_res']
for g in sorted(agg):
    if g[2]=='codemode': continue
    A=agg[g]; ks=sorted({k.split('|')[0] for k in A})
    print(g, '; '.join('%s n=%d chars=%d %.2f%%'%(k,A[k+'|n'],A[k+'|chars'],100*A[k+'|$']/armcost[g]) for k in ks))
