exec(open('load.py').read())
import random; random.seed(1)
import sys
arm,src,kind=sys.argv[1],sys.argv[2],sys.argv[3]
L=[]
for rid,r in runs.items():
    if r['model']=='opus' and r['arm']==arm and r['source']==src:
        for t in turns[rid]:
            if turn_kind(rid,t)==kind: L.append((rid,t['idx']))
for rid,i in random.sample(L,min(12,len(L))):
    for cl in calls[(rid,i)]: print(rid,i,call_kind(cl),'|',(cl['cmd'] or '')[:220].replace('\n','\n'))
