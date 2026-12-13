import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from lib import *
c=con()
R=runs(c)
for model in ['opus','sonnet']:
    print('=====',model)
    tasks=sorted(set(r['task'] for r in R))
    print('%-16s'%'task',''.join('%-22s'%a for a in ['candE1','default','codemode','candE2','direct']))
    for t in tasks:
        row=[]
        for arm,e2 in [('candidate',0),('default',0),('codemode',0),('candidate',1),('direct',1)]:
            rs=[r for r in R if r['model']==model and r['task']==t and r['arm']==arm and (r['exp'].endswith('direct'))==bool(e2)]
            cs=sorted(r['cost'] for r in rs); s=sum(r['status']=='solved' for r in rs)
            row.append('%.3f[%.3f-%.3f]%d/%d %4.1ft'%(sum(cs)/len(cs),cs[0],cs[-1],s,len(rs),sum(r['turns'] for r in rs)/len(rs)))
        print('%-16s'%t,' '.join('%-22s'%x for x in row))
