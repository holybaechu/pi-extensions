import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-moon-econ')
from load import *
c=con()
def solve(X,Y):
  k=len(X[0]); A=[[sum(x[i]*x[j] for x in X) for j in range(k)] for i in range(k)]; b=[sum(x[i]*y for x,y in zip(X,Y)) for i in range(k)]
  M=[A[i]+[b[i]] for i in range(k)]
  for i in range(k):
    p=max(range(i,k),key=lambda r:abs(M[r][i])); M[i],M[p]=M[p],M[i]
    for r in range(k):
      if r!=i:
        f=M[r][i]/M[i][i]; M[r]=[a-f*bb for a,bb in zip(M[r],M[i])]
  return [M[i][k]/M[i][i] for i in range(k)]
for m in ('opus','sonnet'):
  X=[];Y=[]
  for rid,model,src,task,st,cost,nt in runs(c):
    if model!=m: continue
    for t in turns(c,rid):
      X.append((t[11],t[13],t[12],t[9],1)); Y.append(t[2])
  sol=solve(X,Y)
  print(m,'tok/think char %.3f, tok/call char %.3f (cpt %.2f), tok/text char %.3f, per call %.1f, const %.1f'%(sol[0],sol[1],1/sol[1],sol[2],sol[3],sol[4]), len(X))
  # write-back: write_{k+1} ~ a*output_k + b*result_chars_k + const ; and with thinking split
  X=[];Y=[]
  for rid,model,src,task,st,cost,nt in runs(c):
    if model!=m: continue
    T=turns(c,rid); C=calls(c,rid)
    rc=collections.Counter()
    for cl in C: rc[cl[0]]+=cl[7]
    for a,b in zip(T,T[1:]):
      if b[3]==0 and b[0]>0: continue
      X.append((a[2]-0, a[11], rc[a[0]], 1)); Y.append(b[4])
  sol=solve(X,Y)
  print(m,'write_next = %.3f*output + %.3f*think_chars + %.3f*result_chars + %.1f'%tuple(sol))
