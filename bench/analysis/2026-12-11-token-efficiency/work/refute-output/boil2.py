import sqlite3,re,ast,json,random
exec(open('edits.py').read().split('for m in')[0])
random.seed(3)
rows=[c for (c,) in db.execute("select c.cmd from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.model='opus' and r.arm='candidate' and r.source='swe-rebench' and c.cmd like '%.replace(%'")]
for c in random.sample(rows,3):
  s=c
  for mm in hd.finditer(c):
    for o,w in (pairs_py(mm.group(2)) or []):
      s=s.replace(o,'<OLD%d>'%len(o)).replace(w,'<NEW%d>'%len(w))
  print(s[:1500]);print('=========')
