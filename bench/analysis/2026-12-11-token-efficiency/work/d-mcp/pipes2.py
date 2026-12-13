import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-mcp')
from lib import *
P=re.compile(r'shellmode\s+zapier\s+([a-z]\w+)[^|\n;&]*\|\s*(head|grep|tail|cut)\b([^\n;&|]*)')
import random; random.seed(3)
for model in ['opus','sonnet']:
    R=runs(CAND+f" and model='{model}'"); tot=sum(r['cost'] for r in R)
    cost=0; n=0; S=[]
    for r in R:
        T,C=attrib(r)
        for x in C:
            ms=P.findall(x['cmd'] or '')
            if ms: n+=1; cost+=x['rcost']; S.append((r['id'],x['turn'],x['idx'],ms[:2],x['result_chars']))
    print(model,'calls with piped invocations',n,'their whole result cost %.2f%%'%(100*cost/tot))
    for s in random.sample(S,6): print('  ',s)
