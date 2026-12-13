import json,sys
cv=json.load(open('coverage.json'))
task,pats=sys.argv[1],sys.argv[2:]
rows=[(v['model'],v['arm'],v['rep'],k,v) for k,v in cv.items() if v['task'].startswith(task)]
rows.sort(key=lambda r:(r[0],r[1],r[2]))
allf=list(rows[0][4]['cov'].keys())
sel=[f for f in allf if any(p in f for p in pats)]
for f in sel: print('#',f, 'distinct lines', rows[0][4]['cov'][f][3])
for m,a,rep,k,v in rows:
  print(f"{m:6s} {a:9s} r{rep} {k:>4s} {'S' if v['status']=='solved' else '.'}  "+'  '.join(f"{v['cov'][f][0]}/{'c' if v['cov'][f][1] else '-'}{'r' if v['cov'][f][2] else '-'}" for f in sel))
