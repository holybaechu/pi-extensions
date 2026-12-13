import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import *
c=db()
RP,RB,ROTH=0.281,0.588,0.417   # measured tok/char: dir prefix, basename, other (pooled SB regression)
CAP=re.compile(r'omitted\. Full output|Full output saved|\[Showing lines')
def toks(lines, indent_tok):
    t=0
    for l in lines:
        if l.startswith('  '):  t+= indent_tok + (len(l)-1)*RB
        elif l.endswith('/'): t+= (len(l)+1)*RP
        else:
            d,_,b=l.rpartition('/'); t+=(len(d)+1)*RP+(len(b)+1)*RB
    return t
runs=c.execute("select id,model,arm,source,task,cost,turns from runs where exp not like '%direct' and source in ('shellbench','swe-rebench')").fetchall()
agg=collections.defaultdict(lambda: collections.defaultdict(float)); pt=collections.defaultdict(lambda: collections.defaultdict(float))
NT=dict(c.execute("select run,count(*) from turns group by run").fetchall())
for rid,model,arm,src,task,cost,nturn in runs:
    g=(model,src,arm); a=agg[g]; a['n']+=1; a['cost']+=cost
    pt[(model,arm,task)]['cost']+=cost
    N=NT[rid]; p=PR[model]
    for turn,res in c.execute("select turn,result from calls where run=?",(rid,)):
        res=res or ''
        L,bl=blocks(res)
        if not bl: continue
        capped=bool(CAP.search(res))
        a['lcalls']+=1; a['capped']+=capped
        if capped: continue
        unit=p['w']+p['r']*max(N-turn-2,0)
        for i,j in bl:
            seg=[x.rstrip('\r') for x in L[i:j]]
            a['paths']+=len(seg); a['rawch']+=len('\n'.join(seg))
            raw=toks(seg,0)
            for var,series in (('G',False),('S',True)):
                r=render(seg,series)
                if len('\n'.join(r))>=len('\n'.join(seg)): continue
                for it,itok in (('lo',1.0),('mid',0.5),('hi',0.0)):
                    d=raw-toks(r,itok)
                    a[var+it]+=d*unit
                    if it=='mid': pt[(model,arm,task)][var]+=d*unit
                a[var+'ch']+=len('\n'.join(seg))-len('\n'.join(r))
print('tok rates: prefix %.3f basename %.3f; indent tok/line lo=1 mid=.5 hi=0'%(RP,RB))
for g in sorted(agg):
    a=agg[g]; C=a['cost']; n=a['n']
    print(g,'n=%d $/run=%.4f listcalls/run=%.2f capped=%d paths/run=%.0f'%(n,C/n,a['lcalls']/n,a['capped'],a['paths']/n))
    for v in 'GS': print('   %s: chars/run=%.0f  %%cost lo/mid/hi = %.2f / %.2f / %.2f'%(v,a[v+'ch']/n,100*a[v+'lo']/C,100*a[v+'mid']/C,100*a[v+'hi']/C))
print('per task candidate (mid) G / S')
for k in sorted(pt):
    if k[1]=='candidate' and pt[k]['S']>0.001*pt[k]['cost']: print(k[0],k[2][:30],'%.1f %.1f'%(100*pt[k]['G']/pt[k]['cost'],100*pt[k]['S']/pt[k]['cost']))
