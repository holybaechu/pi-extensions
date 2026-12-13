exec(open('load.py').read())
def ols(X,y):
    # normal equations small
    k=len(X[0]); A=[[sum(r[i]*r[j] for r in X) for j in range(k)] for i in range(k)]; b=[sum(r[i]*yy for r,yy in zip(X,y)) for i in range(k)]
    for i in range(k):
        p=A[i][i]
        for j in range(i+1,k):
            f=A[j][i]/p
            for l in range(k): A[j][l]-=f*A[i][l]
            b[j]-=f*b[i]
    x=[0]*k
    for i in reversed(range(k)): x[i]=(b[i]-sum(A[i][j]*x[j] for j in range(i+1,k)))/A[i][i]
    return x
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    for a in ('candidate','default','codemode'):
        R=[rid for rid,r in runs.items() if r['model']==m and r['source']==s and r['arm']==a]
        X=[];y=[]
        for x in R:
            for t in turns[x]: X.append([1,t['cc'],t['th'],t['tx'],1 if t['th']>0 else 0]); y.append(t['out'])
        co=ols(X,y)
        vis=sum(t['cc']+t['th']+t['tx'] for x in R for t in turns[x]); out=sum(t['out'] for x in R for t in turns[x])
        nth=st.mean(sum(1 for t in turns[x] if t['th']>0) for x in R)
        print(m,s,a[:4],'out tok/run %.0f visible chars/run %.0f ratio %.2f chars/tok'%(out/len(R),vis/len(R),vis/out),'| fit: icpt %.0f, /callchar %.3f, /thinkchar %.3f, /textchar %.3f, think-turn bump %.0f'%tuple(co),'| thinking turns/run %.2f'%nth)
