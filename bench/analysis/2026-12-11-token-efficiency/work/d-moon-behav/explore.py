import sys;sys.path.insert(0,'.')
from phases import *
src=sys.argv[1]
for m in ['opus','sonnet']:
  print('=====',m,src)
  for task in sorted({runs[r]['task'] for r in runs if runs[r]['source']==src}):
    rs=[r for r in runs if runs[r]['task']==task and runs[r]['model']==m]
    out=[]
    for r in sorted(rs,key=lambda r:runs[r]['cost']):
        ph,kinds,f,l=phases(r)
        seg,pre=segcost(r)
        exr=sum(cl['rc'] or 0 for i in range(min(f,len(kinds))) for cl in C.get((r,T[r][i]['idx']),[]))
        out.append('%s%s $%.3f ex%d/%dk/$%.3f'%(runs[r]['arm'][:2],'+' if runs[r]['status']=='solved' else 'x',runs[r]['cost'],min(f,len(kinds)),exr//1000,ph['explore']+ph['repro']))
    print(task[:20].ljust(20),' | '.join(out))
