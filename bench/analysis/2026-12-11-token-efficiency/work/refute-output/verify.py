import sqlite3,collections,re,json
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':20e-6,'sonnet':10e-6}
for m in ('opus','sonnet'):
  for arm in ('candidate','default','codemode'):
    runs=db.execute("select id,cost from runs where exp not like '%direct' and model=? and arm=? and source='swe-rebench'",(m,arm)).fetchall()
    cost=sum(c for _,c in runs);n=len(runs)
    ed=0;ver=0;vout=0;vres=0;edtool=0;edtoolver=0;inl=0
    for rid,_ in runs:
      cl=db.execute("select turn,tool,cmd,args_json,result_chars,result from calls where run=? order by turn,idx",(rid,)).fetchall()
      outs={t:o for t,o in db.execute("select idx,output from turns where run=?",(rid,))}
      for i,(t,tool,cmd,aj,rc,res) in enumerate(cl):
        c=cmd or ''
        isedit = tool=='edit' or ('.replace(' in c and 'write' in c) or 'tools.edit' in c
        if not isedit: continue
        ed+=1
        if tool=='edit': edtool+=1
        # same call already verifies?
        if re.search(r'git diff|sed -n|grep -n',c) and tool!='edit': inl+=1
        if i+1<len(cl):
          t2,tool2,c2,_,rc2,_=cl[i+1]; c2=c2 or ''
          if t2!=t and re.search(r'git diff|sed -n|cat |grep -n|head|tools\.read|^read',c2) and not re.search(r'pytest|mvn|gradle|npm test|cargo test|go test|python3? -m|tox',c2) and tool2!='edit':
            ver+=1;vres+=rc2 or 0;vout+=outs.get(t2,0)
            if tool=='edit': edtoolver+=1
    print(m,arm,'edit calls',ed,'(edit tool %d, followed by check %d)'%(edtool,edtoolver),'inline check',inl,'next-turn check-only calls',ver,'out tok of those turns/run %d result ch/run %d'%(vout/n,vres/n))
