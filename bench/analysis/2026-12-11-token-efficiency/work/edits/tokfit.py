import sqlite3,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
def rawlen(o):
    if isinstance(o,str): return len(o)
    if isinstance(o,dict): return sum(len(k)+rawlen(v) for k,v in o.items())
    if isinstance(o,list): return sum(rawlen(v) for v in o)
    return len(str(o))
def solve(X,y):
    n=len(X[0]);A=[[sum(x[i]*x[j] for x in X) for j in range(n)] for i in range(n)];b=[sum(x[i]*yy for x,yy in zip(X,y)) for i in range(n)]
    for i in range(n):
        p=A[i][i]
        for j in range(i+1,n):
            f=A[j][i]/p
            for k in range(n): A[j][k]-=f*A[i][k]
            b[j]-=f*b[i]
    s=[0]*n
    for i in reversed(range(n)): s[i]=(b[i]-sum(A[i][k]*s[k] for k in range(i+1,n)))/A[i][i]
    return s
for model in ('opus','sonnet'):
  rows=db.execute("select t.run,t.idx,t.output,t.thinking_chars,t.text_chars,t.call_chars from turns t join runs r on r.id=t.run where r.model=? and r.source!='automationbench'",(model,)).fetchall()
  calls={}
  for run,turn,aj in db.execute("select c.run,c.turn,c.args_json from calls c join runs r on r.id=c.run where r.model=? and r.source!='automationbench'",(model,)):
    a=json.loads(aj); calls.setdefault((run,turn),[0,0]); calls[(run,turn)][0]+=rawlen(a); calls[(run,turn)][1]+=len(json.dumps(a,ensure_ascii=False))
  for label,filt in (('nothink',lambda r:r[3]==0),('all',lambda r:True)):
    sel=[r for r in rows if filt(r) and r[5]>0]
    for form in (0,1):
      X=[[1,r[3]+(1 if label=='nothink' else 0)*0.0001*r[0]%1,r[4],calls.get((r[0],r[1]),[0,0])[form]] for r in sel]; y=[r[2] for r in sel]
      s=solve(X,y)
      pred=[sum(a*b for a,b in zip(x,s)) for x in X]; sse=sum((p-yy)**2 for p,yy in zip(pred,y)); sst=sum((yy-sum(y)/len(y))**2 for yy in y)
      print(model,label,len(sel),'raw' if form==0 else 'json', 'intercept %.0f tok/thinkchar %.3f tok/textchar %.3f tok/argchar %.4f (chars/tok %.2f) R2 %.3f'%(s[0],s[1],s[2],s[3],1/s[3],1-sse/sst))
