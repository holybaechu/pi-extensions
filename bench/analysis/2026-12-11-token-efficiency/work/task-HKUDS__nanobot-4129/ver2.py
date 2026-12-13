import sqlite3,json,os,re
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
first=True
for r,td,st in db.execute("select id,trial_dir,status from runs where task='HKUDS__nanobot-4129' and exp not like '%direct' order by model,arm,rep"):
    p=td+'/verifier/report.json'
    j=json.load(open(p))
    if first: print(json.dumps(j)[:1500]); first=False
    t=open(td+'/verifier/test-stdout.txt',errors='replace').read()
    fails=re.findall(r'^(FAILED|ERROR) (\S+)',t,re.M)
    summ=[l for l in t.splitlines() if re.search(r'(passed|failed).* in [\d.]+s',l)]
    print('==',r,st,len(t),summ[-1:] ,fails[:8])
