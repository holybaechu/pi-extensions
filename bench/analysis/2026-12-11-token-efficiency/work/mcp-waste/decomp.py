import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from lib import *
c=con()
def decomp(r):
    p=PR[r['model']]; T,C=attrib(c,r['id'],r['model']); n=len(T)
    d=collections.Counter()
    P=T[0]['cache_write']+T[0]['cache_read']+T[0]['input']
    d['prefix']=(T[0]['cache_write']*p['w']+T[0]['cache_read']*p['r']+T[0]['input']*p['i']+P*p['r']*(n-1))/1e6
    for t,x in enumerate(T):
        d['out']+=x['output']*p['o']/1e6
        later=max(0,n-t-2)
        if t+1<n: d['out_ctx']+=x['output']*(p['w']+p['r']*later)/1e6
    for x in C: d['results']+=x['rcost']
    d['total']=sum(x['cost'] for x in T)
    d['resid']=d['total']-d['prefix']-d['out']-d['out_ctx']-d['results']
    return d,T,C
if __name__=='__main__':
    agg=collections.defaultdict(collections.Counter); N=collections.Counter()
    for r in runs(c):
        k=(r['model'],r['arm'],r['exp'][-6:]=='direct')
        d,_,_=decomp(r); agg[k].update(d); N[k]+=1
    for k in sorted(agg):
        a=agg[k]; n=N[k]
        print(k,n,'total/run %.4f'%(a['total']/n),' '.join('%s %.1f%%'%(x,100*a[x]/a['total']) for x in ['prefix','out','out_ctx','results','resid']))
