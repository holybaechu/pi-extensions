import sqlite3,re,collections
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
M=re.compile(r'\[\.\.\. ?[\d,]+ (lines|bytes|chars)[^\]]*omitted[^\]]*\]|Full output: (\S+)')
for model in ['opus','sonnet']:
  runs=c.execute("select id,task,status from runs where model=? and source='shellbench' and arm='candidate' and exp not like '%direct'",(model,)).fetchall()
  ncut=0; runsw=set(); nxt=collections.Counter(); multi=0; ex=[]
  for rid,task,st in runs:
    calls=c.execute("select turn,idx,cmd,result from calls where run=? order by turn,idx",(rid,)).fetchall()
    for i,(t,ix,cmd,res) in enumerate(calls):
      if res and re.search(r'lines omitted|Full output:',res):
        ncut+=1; runsw.add(rid)
        if res.count('\n=== ')+res.startswith('=== ')>=2 or 'for f in' in cmd: multi+=1
        m=re.search(r'Full output: ?(\S+)',res); path=m.group(1).rstrip('.]') if m else None
        nx=[x for x in calls if x[0]>t]
        if not nx: nxt['none']+=1; continue
        ncmd=nx[0][2]
        if path and (path in ncmd or re.search(r'/tmp/[^ ]*(pi-|shellmode|output)',ncmd)): nxt['savedlog']+=1
        else: nxt['other']+=1
        if len(ex)<3: ex.append((rid,t,res[res.find('omitted')-60:res.find('omitted')+120]))
  print(model,'cuts',ncut,'runs',len(runsw),'multi-file',multi,dict(nxt))
  for e in ex: print('  ',e)
for model in ['opus','sonnet']:
  for arm in ['default','codemode']:
    r=c.execute("select count(*),sum(case when result_chars>10240 then result_chars else 0 end)*1.0/sum(result_chars), sum(result_chars>10240) from calls c join runs r on r.id=c.run where r.model=? and r.arm=? and r.source='shellbench' and r.exp not like '%direct'",(model,arm)).fetchone()
    print(model,arm,r)
