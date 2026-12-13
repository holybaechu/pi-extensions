import sqlite3,re,json
for db in ['heldout','edge3']:
    c=sqlite3.connect(f'D:/Projects/epsilon/.audit/edge3/{db}.db')
    print('==',db)
    for rid,model,arm,task,status,turn,cmd,args,tms,res in c.execute("select r.id,r.model,r.arm,r.task,r.status,k.turn,k.cmd,k.args_json,k.tool_ms,k.result from calls k join runs r on r.id=k.run where r.source='swe-rebench' and r.exp not like '%direct%' and k.result like '%timed out after%' order by r.model,r.arm"):
        to=None
        try: to=json.loads(args).get('timeout')
        except Exception: pass
        m=re.search(r'timed out after (\d+)',res)
        c2=(cmd or args or '')
        edit=bool(re.search(r"sed -i|python3? - <<|cat >|perl -|node - <<|tools\.edit|tools\.write",c2))
        print(model,arm[:4],task[:14],rid,status[:3],'t',turn,'to',to,'killed',m.group(1) if m else '?','ms',tms,'edit' if edit else '-',c2[:110].replace('\n',' '))
