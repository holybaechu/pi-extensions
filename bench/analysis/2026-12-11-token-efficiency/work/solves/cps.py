import sqlite3
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for m in ('opus','sonnet'):
  for src in ('swe-rebench','shellbench','coding'):
    row=[]
    for a in ('candidate','default','codemode'):
      w="source!='automationbench'" if src=='coding' else f"source='{src}'"
      n,s,c,cu=db.execute(f"select count(*),sum(status='solved'),sum(cost),sum(case when status='unsolved' then cost else 0 end) from runs where model=? and arm=? and exp not like '%direct' and {w}",(m,a)).fetchone()
      row.append(f"{a}: {s}/{n} ${c:.2f} $/solved {c/s:.3f} unsolved-spend {cu/c*100:.0f}%")
    print(m,src,' | '.join(row))
# excluding tasks no arm can solve for that model (all-fail cells) -> cost per solved on solvable tasks
print()
for m in ('opus','sonnet'):
  dead=[t for (t,) in db.execute("select task from runs where model=? and exp not like '%direct' and source!='automationbench' group by task having sum(status='solved')=0",(m,))]
  print(m,'tasks never solved by any arm:',dead)
  for a in ('candidate','default','codemode'):
    c,=db.execute(f"select sum(cost) from runs where model=? and arm=? and exp not like '%direct' and source!='automationbench' and task in ({','.join('?'*len(dead))})",(m,a,*dead)).fetchone()
    tot,=db.execute("select sum(cost) from runs where model=? and arm=? and exp not like '%direct' and source!='automationbench'",(m,a)).fetchone()
    print('  ',a,f"spend on never-solved tasks ${c:.2f} = {c/tot*100:.1f}% of coding spend")
