import sqlite3,json,os
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
out=open('swe_fails.txt','w',encoding='utf-8')
rows=db.execute("select id,model,arm,task,rep,status,cost,trial_dir,turns,agent_sec from runs where source='swe-rebench' and exp not like '%direct' order by task,model,arm,rep").fetchall()
for id,m,a,t,rep,s,c,d,tu,sec in rows:
  p=d+'/verifier/report.json'
  h=f"### run {id} {t[:20]} {m} {a} r{rep} {s} ${c:.3f} turns={tu} sec={sec:.0f}"
  if not os.path.exists(p):
    out.write(h+f" NO REPORT {os.listdir(d+'/verifier')}\n"); continue
  r=json.load(open(p,encoding='utf-8'))
  f2p={k:v for k,v in r.get('fail_to_pass',{}).items() if v!='PASSED'}
  p2p={k:v for k,v in r.get('pass_to_pass',{}).items() if v!='PASSED'}
  out.write(h+f" counts={r.get('parsed_counts')} f2p_bad={len(f2p)}/{len(r.get('fail_to_pass',{}))} p2p_bad={len(p2p)}/{len(r.get('pass_to_pass',{}))}\n")
  if s=='unsolved':
    for k,v in list(f2p.items())[:3]+list(p2p.items())[:3]: out.write(f"    {v} {k[-110:]}\n")
