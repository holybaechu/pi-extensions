import sys;sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-mcp')
from base import *
def comp(l):
    l=re.sub(r'\[--(\w+)\]',r'\1:bool',l)
    l=re.sub(r'\[--(\w+) <(str|string)>\]',r'\1',l)
    l=re.sub(r'\[--(\w+) <(\w+)>\]',r'\1:\2',l)
    l=re.sub(r'\[--(\w+) <([^>]+)>\]',r'\1:\2',l)
    l=re.sub(r'--(\w+) <(str|string)>',r'*\1',l)
    l=re.sub(r'--(\w+) <([^>]+)>',r'*\1:\2',l)
    return l
ex=None
for m in ['opus','sonnet']:
    b,_,_=tpc(m); R=runs(m); tot=sum(r['cost'] for r in R); a=0;z=0;sv=0;helps=0;usage=0
    for r in R:
        T=turns(r['id']); n=len(T)
        for c in calls(r['id']):
            cmd=c['cmd'] or ''
            helps+=len(re.findall(r'--help',cmd))
            if '--list' in cmd:
                for l in (c['result'] or '').split('\n'):
                    if re.match(r'^\s*\w+ .*--',l):
                        x=comp(l); a+=len(l); z+=len(x); sv+=(len(l)-len(x))*b*unit(m,n,c['turn'])
                        if ex is None: ex=(l,x)
    print(m,'list chars',a,'->',z,'(%.0f%%) saving %.2f%%  --help mentions %d'%(100*(a-z)/a,100*sv/tot,helps))
print(ex[0]);print(ex[1])
