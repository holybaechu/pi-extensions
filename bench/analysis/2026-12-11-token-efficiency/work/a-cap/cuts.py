import sqlite3,re,json,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
M=re.compile(r'\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^\]]*?: ([^\]\s]+)\]')
rows=db.execute("""select r.id,r.model,r.source,r.task,r.status,r.cost,c.turn,c.idx,c.cmd,c.result,c.result_chars from calls c join runs r on r.id=c.run
 where r.arm='candidate' and r.exp like 'confirm-%' and r.exp not like '%direct' """).fetchall()
ev=[]
for rid,m,src,task,st,cost,turn,idx,cmd,res,rc in rows:
  if res and M.search(res):
    mm=M.search(res); ev.append(dict(run=rid,model=m,src=src,task=task,st=st,turn=turn,idx=idx,omit=int(mm.group(1)),path=mm.group(2),cmd=cmd,rc=rc))
c=collections.Counter((e['model'],e['src']) for e in ev); print(c)
nr=collections.Counter((m,s) for m,s in db.execute("select model,source from runs where arm='candidate' and exp like 'confirm-%' and exp not like '%direct'"))
print(nr)
json.dump(ev,open('cuts.json','w'))
