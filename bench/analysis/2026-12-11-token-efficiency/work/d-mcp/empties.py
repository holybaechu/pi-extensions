# Empty successes and missing-required-flag errors in Shellmode AB runs, by run outcome.
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from seg import *
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    st=collections.Counter(); per=collections.defaultdict(lambda: collections.Counter())
    for r in R:
        T,C=attrib(r)
        for x in C:
            res=x['result'] or ''; cmd=x['cmd'] or ''
            e=len(re.findall(r'^rows: \[\]$',res,re.M))+len(re.findall(r'"rows": \[\]',res))
            if e and 'get_many_rows' in cmd:
                st['empty_rows']+=e; per[r['task']][(r['status'],'empty')]+=e
                if not re.search(r'get_many_rows[^\n|;&]*--spreadsheet',cmd): st['empty_no_ss_flag']+=e
            w=len(re.findall(r"not found in spreadsheet ''",res))
            if w: st['ws_no_ss']+=w; per[r['task']][(r['status'],'ws_no_ss')]+=w; st['ws_no_ss_cost']+=x['rcost']
    print('==',model,dict(st))
    for t,d in per.items(): print('   ',t,dict(d))
