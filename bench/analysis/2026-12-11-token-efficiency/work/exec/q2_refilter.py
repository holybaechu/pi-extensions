import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/exec')
from classify import *
from collections import defaultdict
runs,nt,calls=load("r.source='swe-rebench' and r.exp not like '%direct'")
byrun=defaultdict(list)
for x in calls: byrun[x['run']].append(x)
A=defaultdict(lambda:defaultdict(float)); ex=[]
def norm(s): return re.sub(r"\s+"," ",re.sub(r"-q\b|--quiet\b","",s)).strip()
for run,L in byrun.items():
    m,arm=runs[run][1],runs[run][2]; a=A[(m,arm)]
    for i,x in enumerate(L):
        if x['cls'] not in('test','build'): continue
        body=x['res'].strip()
        if x['filt'] and (len(body)<40 or body.startswith('(no output)')): a['empty']+=1
        # find previous test/build call with same normalized core
        for j in range(i-1,-1,-1):
            y=L[j]
            if y['cls'] in('test','build') and norm(y['core'])==norm(x['core']) and x['core']:
                between=L[j+1:i]
                if any(z['mod'] for z in between) or x['mod']: a['rerun_after_edit']+=1
                else:
                    a['refilter']+=1; a['refilter_s']+=x['ms']/1000
                    usd=turn_cost(run,x['turn'],nt)/max(1,sum(1 for z in L if z['turn']==x['turn']))+result_cost(run,x['turn'],x['rc'],m,'swe-rebench',nt)
                    a['refilter_usd']+=usd
                    ex.append((m,arm,run,y['turn'],x['turn'],x['ms']//1000,round(usd,4),y['sh'][-160:].replace('\n',' '),'||',x['sh'][-160:].replace('\n',' '),'|| prev res:',y['res'][:120].replace('\n',' ')))
                break
cost=defaultdict(float);n=defaultdict(int)
for r in runs.values(): cost[(r[1],r[2])]+=r[6]; n[(r[1],r[2])]+=1
for k in sorted(A):
    a=A[k]; print(k,'empty-filtered',int(a['empty']),'rerun_after_edit',int(a['rerun_after_edit']),'pure refilter',int(a['refilter']),'sec',round(a['refilter_s']),'$',round(a['refilter_usd'],3),'pct',round(100*a['refilter_usd']/cost[k],2))
for e in ex: print(*e,sep=' | ')
