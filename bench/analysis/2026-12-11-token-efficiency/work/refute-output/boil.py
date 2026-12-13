import sqlite3,re,ast,json
exec(open('edits.py').read().split('for m in')[0])
for m in ('opus','sonnet'):
  for arm in ('candidate','default'):
    tot=0;pay=0;ops=0;calls=0
    for (c,tool,aj) in db.execute("select c.cmd,c.tool,c.args_json from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.model=? and r.arm=? and r.source='swe-rebench'",(m,arm)):
      if tool=='edit':
        d=json.loads(aj);pp=[(e['oldText'],e['newText']) for e in d['edits']]
        if pp: calls+=1;ops+=len(pp);tot+=len(aj);pay+=sum(len(json.dumps(o))+len(json.dumps(w))-4 for o,w in pp)
        continue
      c=c or ''
      prs=[];
      for mm in hd.finditer(c):
        p=pairs_py(mm.group(2))
        if p: prs+=p
      if prs and len(prs)>0:
        calls+=1;ops+=len(prs);tot+=len(c);pay+=sum(len(o)+len(w) for o,w in prs)
    print(m,arm,'edit calls',calls,'ops',ops,'non-payload chars/op %.0f'%((tot-pay)/max(ops,1)),'per call %.0f'%((tot-pay)/max(calls,1)))
