import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/mcp-waste')
from classify import *
c=con()
def percall(r):
    p=PR[r['model']]; T,C=attrib(c,r['id'],r['model']); n=len(T)
    byt=collections.defaultdict(list)
    for x in C: byt[x['turn']].append(x)
    for t,cs in byt.items():
        tt=T[t]; later=max(0,n-t-2)
        outc=tt['output']*(p['o']+p['w']+p['r']*later)/1e6
        req=(tt['cache_read']*p['r'])/1e6
        ac=sum(x['arg_chars'] for x in cs) or 1
        for x in cs:
            sh=x['arg_chars']/ac
            x['ocost']=outc*sh; x['reqcost']=req*sh; x['all']=x['ocost']+x['rcost']
    return T,C
if __name__=='__main__':
    R=runs(c,"source='automationbench' and arm='candidate'")
    for model in ['opus','sonnet']:
        tot=sum(r['cost'] for r in R if r['model']==model); nr=sum(1 for r in R if r['model']==model)
        agg=collections.defaultdict(lambda:[0,0,0,0,0,0])
        for r in R:
            if r['model']!=model: continue
            T,C=percall(r)
            for x in C:
                a=agg[label(x)]; a[0]+=1; a[1]+=x['ocost']; a[2]+=x['rcost']; a[3]+=x['reqcost']; a[4]+=x['result_chars']; a[5]+=x['rtok']
        print('====',model,'runs',nr,'total $%.3f'%tot,'$/run %.4f'%(tot/nr))
        print('%-18s %5s %8s %8s %8s %7s %7s %9s'%('label','n','out$','res$','req$','%out+res','%+req','rchars/call'))
        for k,a in sorted(agg.items(),key=lambda kv:-(kv[1][1]+kv[1][2])):
            print('%-18s %5d %8.3f %8.3f %8.3f %6.1f%% %6.1f%% %9.0f'%(k,a[0],a[1],a[2],a[3],100*(a[1]+a[2])/tot,100*(a[1]+a[2]+a[3])/tot,a[4]/a[0]))
