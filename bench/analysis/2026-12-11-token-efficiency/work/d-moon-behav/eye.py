import sys;sys.path.insert(0,'.')
from load import *
import random
random.seed(int(sys.argv[2]) if len(sys.argv)>2 else 1)
src=sys.argv[1]
rs=[r for r in runs if runs[r]['source']==src and runs[r]['arm']=='candidate']
for rid in random.sample(rs,3):
    print('#### run',rid,runs[rid]['model'],runs[rid]['task'])
    for t in T[rid]:
        for cl in C.get((rid,t['idx']),[]):
            k=call_kind(cl,src)
            print(t['idx'],k.ljust(9),(cl['cmd'] or cl['args'] or '')[:160].replace('\n',' | '))
