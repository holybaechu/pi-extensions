# Per task: list tokens (measured from cache-write delta of list-only turns), flags, chars; fit tokens per flag
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from phases import *
R=runs(c,"source='automationbench' and arm='candidate'")
d=collections.defaultdict(list)
for r in R:
    T,C=percall(r)
    for x in C:
        if (x['cmd'] or '').strip()=='shellmode zapier --list' and sum(1 for y in C if y['turn']==x['turn'])==1:
            res=x['result']; nfl=len(re.findall(r'--\w+',res)); ntools=len([l for l in res.split('\n') if l.strip()])
            desc=sum(len(l.split(': ',1)[1]) if ': ' in l else 0 for l in res.split('\n'))
            words=len(re.findall(r'\w+',res))
            d[r['task']].append((x['rtok'],len(res),nfl,ntools,desc,words))
rows=[]
for t,l in sorted(d.items()):
    tk=sorted(a[0] for a in l)[len(l)//2]; a=l[0]
    rows.append((tk,)+a[1:]); print('%-16s n %2d tok(med) %5.0f chars %5d flags %3d tools %2d desc-chars %4d  chars/tok %.2f tok/flag(raw) %.1f'%(t,len(l),tk,a[1],a[2],a[3],a[4],a[1]/tk,tk/a[2]))
# least squares tok = a*flags + b*desc_chars + c*tools
import itertools
X=[(r[2],r[4],r[3]) for r in rows]; Y=[r[0] for r in rows]
# normal equations 3x3
def solve(X,Y):
    n=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)]; b=[sum(x[i]*y for x,y in zip(X,Y)) for i in range(n)]
    for i in range(n):
        p=A[i][i]
        for j in range(i+1,n):
            f=A[j][i]/p
            for k in range(n): A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    s=[0]*n
    for i in reversed(range(n)): s[i]=(b[i]-sum(A[i][k]*s[k] for k in range(i+1,n)))/A[i][i]
    return s
print('fit tok = %.2f*flags + %.3f*desc_chars + %.1f*tools'%tuple(solve(X,Y)))
