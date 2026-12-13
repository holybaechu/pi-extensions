import sqlite3,json,os
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
print(db.execute("select text from system where run=23 and section='user'").fetchone()[0])
for r,td,st in db.execute("select id,trial_dir,status from runs where task='HKUDS__nanobot-4129' and exp not like '%direct' order by model,arm,rep"):
    p=td+'/verifier/report.json'
    print('==',r,st)
    try:
        j=json.load(open(p))
        for k,v in j.items():
            ts=v.get('tests_status',{})
            for kk,vv in ts.items():
                print(' ',kk,'success',len(vv.get('success',[])),'failure',vv.get('failure',[]))
    except Exception as e: print(e)
