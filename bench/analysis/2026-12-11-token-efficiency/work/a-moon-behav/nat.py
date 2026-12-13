import sys;sys.path.insert(0,'.')
from p1 import *
import statistics as st
def wrote_test(r):
    for t in T[r]:
        for c in C.get((r,t['idx']),[]):
            if any(iswrite_test(w) for w in call_writes(c)): return True
            if c['tool']=='codemode' and re.search(r"(tools\.write\(\{\s*path:\s*['\"`][^'\"`]*(_test\.|test_|\.spec\.|Test\.java|/tests?/))",c['cmd'] or ''): return True
    return False
for m in ['opus','sonnet']:
  print('=====',m)
  tot=collections.Counter()
  for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']=='swe-rebench'}):
    rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m]
    line=[]
    for r in sorted(rs,key=lambda r:(runs[r]['arm'],r)):
        w=wrote_test(r); s=runs[r]['status']=='solved'
        tot[(runs[r]['arm'],w,s)]+=1
        line.append('%d%s%s%s$%.2f'%(r,runs[r]['arm'][:2],'T' if w else '-','+' if s else 'x',runs[r]['cost']))
    print(task[:14].ljust(14),' '.join(line))
  for k in sorted(tot): print('  ',k,tot[k])
