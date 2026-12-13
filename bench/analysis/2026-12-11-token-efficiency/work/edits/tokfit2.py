import sqlite3,json
exec(open('tokfit.py').read().split("for model in")[0])
for model in ('opus','sonnet'):
  rows=db.execute("select t.run,t.idx,t.output,t.thinking_chars,t.text_chars,t.call_chars,r.arm from turns t join runs r on r.id=t.run where r.model=? and r.source!='automationbench' and t.thinking_chars=0",(model,)).fetchall()
  calls={}
  for run,turn,aj in db.execute("select c.run,c.turn,c.args_json from calls c join runs r on r.id=c.run where r.model=? and r.source!='automationbench'",(model,)):
    a=json.loads(aj); d=calls.setdefault((run,turn),[0,0,0]); d[0]+=rawlen(a); d[1]+=len(json.dumps(a,ensure_ascii=False))-rawlen(a); d[2]+=1
  sel=[r for r in rows if r[5]>0]
  X=[[1,r[4],calls[(r[0],r[1])][0],calls[(r[0],r[1])][1],calls[(r[0],r[1])][2]] for r in sel]; y=[r[2] for r in sel]
  s=solve(X,y); print(model,len(sel),'int %.0f text %.3f raw %.4f escape+keys %.4f percall %.1f'%tuple(s))
  tr=sum(x[2] for x in X); te=sum(x[3] for x in X); print(' raw chars',tr,'json overhead chars',te, 'ratio %.3f'%(te/tr))
  for arm in ('candidate','default','codemode'):
    s2=[r for r in sel if r[6]==arm]; X=[[1,r[4],calls[(r[0],r[1])][0]+calls[(r[0],r[1])][1]] for r in s2]; y=[r[2] for r in s2]
    s=solve(X,y); print('  ',arm,len(s2),'int %.0f text %.3f jsonchar %.4f -> %.2f c/t'%(s[0],s[1],s[2],1/s[2]))
