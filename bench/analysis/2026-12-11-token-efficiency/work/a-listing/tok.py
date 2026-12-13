import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/a-listing')
from common import *
c=db()
T={}
for run,idx,out,cw,cr,nc in c.execute("select run,idx,output,cache_write,cache_read,n_calls from turns"): T[(run,idx)]=(out,cw,cr,nc)
rows=[]
for run,model,arm,src in c.execute("select id,model,arm,source from runs where exp not like '%direct' and source in ('shellbench','swe-rebench') and arm in ('candidate','default')").fetchall():
    for turn,res,argc in c.execute("select turn,result,arg_chars from calls where run=? and tool='bash'",(run,)):
        if (run,turn) not in T or (run,turn+1) not in T: continue
        out,cw,cr,nc=T[(run,turn)]
        if nc!=1: continue
        o2,cw2,cr2,_=T[(run,turn+1)]
        # require prefix continuity
        if cr2 < cr+cw-50: continue
        y=cw2-out
        L,bl=blocks(res or '')
        lc=sum(len('\n'.join(L[i:j]))+1 for i,j in bl)
        oc=len(res or '')-lc
        # dir-prefix part vs basename part of listing chars
        pc=bc=0
        for i,j in bl:
            for l in L[i:j]:
                d,_,b=l.rpartition('/'); pc+=len(d)+1; bc+=len(b)+1
        rows.append((model,src,y,lc,oc,pc,bc,len(L)))
def ols(X,Y):
    n=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)]; b=[sum(x[i]*y for x,y in zip(X,Y)) for i in range(n)]
    # gauss
    M=[A[i]+[b[i]] for i in range(n)]
    for i in range(n):
        p=max(range(i,n),key=lambda r:abs(M[r][i])); M[i],M[p]=M[p],M[i]
        for r in range(n):
            if r!=i:
                f=M[r][i]/M[i][i]; M[r]=[a-f*bb for a,bb in zip(M[r],M[i])]
    return [M[i][n]/M[i][i] for i in range(n)]
for src in ('shellbench','swe-rebench'):
  for model in ('opus','sonnet'):
    R=[r for r in rows if r[1]==src and r[0]==model]
    X=[(1,r[3],r[4]) for r in R]; Y=[r[2] for r in R]
    co=ols(X,Y)
    print(src,model,'n=',len(R),'n_list=',sum(1 for r in R if r[3]>0),'const %.0f  tok/char listing %.4f (%.2f c/t) other %.4f (%.2f c/t)'%(co[0],co[1],1/co[1] if co[1] else 0,co[2],1/co[2]))
    if src=='shellbench':
        X=[(1,r[5],r[6],r[4]) for r in R]; co=ols(X,Y)
        print('   split: dirprefix %.2f c/t  basename %.2f c/t  other %.2f c/t'%(1/co[1],1/co[2],1/co[3]))
        # pure listing results: listing >=85% of chars
        P=[r for r in R if r[3]>0 and r[3]>=0.85*(r[3]+r[4]) and r[3]>1500]
        if P: print('   pure listing calls',len(P),'chars/tok (y-60 const) median', sorted((r[3]+r[4])/max(1,r[2]-co[0]) for r in P)[len(P)//2])
print('pooled SB both models, model-specific const')
R=[r for r in rows if r[1]=='shellbench']
X=[(1 if r[0]=='opus' else 0,1 if r[0]=='sonnet' else 0,r[5],r[6],r[4]) for r in R]; Y=[r[2] for r in R]
co=ols(X,Y); print('   dirprefix %.2f c/t  basename %.2f c/t  other %.2f c/t'%(1/co[2],1/co[3],1/co[4]))
import random
random.seed(1); bs=[]
for k in range(200):
    S=[random.choice(R) for _ in R]
    X=[(1 if r[0]=='opus' else 0,1 if r[0]=='sonnet' else 0,r[5],r[6],r[4]) for r in S]; Y=[r[2] for r in S]
    cc=ols(X,Y); bs.append(cc[2])
bs.sort(); print('   dirprefix tok/char 5-50-95%%: %.3f %.3f %.3f -> c/t %.2f %.2f %.2f'%(bs[10],bs[100],bs[190],1/bs[190],1/bs[100],1/bs[10]))
