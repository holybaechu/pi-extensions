import sqlite3,sys,math,statistics as st
from collections import defaultdict
for db in ['D:/Projects/epsilon/.audit/edge3/heldout.db','D:/Projects/epsilon/.audit/edge3/edge3.db']:
    c=sqlite3.connect(db)
    print(db)
    for model in ['opus','sonnet']:
        d=defaultdict(lambda: defaultdict(list))
        for task,arm,cost,warm,st_,turns in c.execute("select task,arm,cost,c_warm,status,turns from runs where model=? and source='swe-rebench' and exp not like '%direct%'",(model,)):
            d[task][arm].append((cost,warm,st_,turns))
        for inc in [0,1]:
          tot={}
          for arm in ['candidate','default','codemode']:
            tot[arm]=st.mean(st.mean(x[0]+(x[1] if inc else 0) for x in d[t][arm]) for t in d)
          R=math.exp(st.mean(math.log(st.median(x[0]+(x[1] if inc else 0) for x in d[t]['candidate'])/st.median(x[0]+(x[1] if inc else 0) for x in d[t]['codemode'])) for t in d))
          Rd=math.exp(st.mean(math.log(st.median(x[0]+(x[1] if inc else 0) for x in d[t]['candidate'])/st.median(x[0]+(x[1] if inc else 0) for x in d[t]['default'])) for t in d))
          print(model,'warm' if inc else 'nowarm',{k:round(v,4) for k,v in tot.items()},'gap',round(tot['candidate']-tot['codemode'],4),'R',round(R,3),'Rd',round(Rd,3))
        for t in sorted(d):
            print('  ',t[:20],*[ (arm[:4],[round(x[0]+x[1],3) for x in d[t][arm]],sum(x[2]=='solved' for x in d[t][arm]),[x[3] for x in d[t][arm]]) for arm in ['candidate','codemode','default']])
