import sqlite3,json,sys,os
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
out=open('sb_fails.txt','w',encoding='utf-8')
rows=db.execute("select id,model,arm,task,rep,status,cost,trial_dir from runs where source='shellbench' and exp not like '%direct' order by task,model,arm,rep").fetchall()
for id,m,a,t,rep,s,c,d in rows:
  p=d+'/verifier/scorecard.json'
  if not os.path.exists(p):
    vd=d+'/verifier'
    out.write(f"\n### run {id} {t} {m} {a} r{rep} {s} ${c:.3f} NO SCORECARD verifier={os.listdir(vd) if os.path.exists(vd) else None}\n"); continue
  sc=json.load(open(p,encoding='utf-8'))
  items=[]
  for k,v in sc.items():
    if isinstance(v,list) and v and isinstance(v[0],dict) and 'pass' in v[0]:
      for it in v: items.append((k,it))
  fails=[(k,it) for k,it in items if not it.get('pass')]
  out.write(f"\n### run {id} {t} {m} {a} r{rep} {s} ${c:.3f} items={len(items)} fails={len(fails)} combined={sc.get('combined_pass')}\n")
  out.write(f"  added={sc.get('capture',{}).get('added')}\n")
  for k,it in fails:
    out.write(f"  FAIL {k}/{it.get('id')}: {it.get('reason')}\n")
