"""Replay listing renderer and repeated-line folders over every recorded result of coding runs (E1), all arms.
Cost of removed tokens = tokens x (cache write + cache read x later requests). Capped results: saving 0."""
import sys; sys.path.insert(0,'D:/Projects/epsilon/.audit/edge3/work/d-listing')
from lib import *
c=db()
CPT={'swe-rebench':2.6,'shellbench':2.25}
runs=c.execute("select id,model,arm,source,task,status,cost from runs where exp not like '%direct' and source!='automationbench'").fetchall()
NT=dict(c.execute("select run,count(*) from turns group by run").fetchall())
info={r[0]:r for r in runs}
calls=collections.defaultdict(list)
for run,turn,idx,res in c.execute("select c.run,c.turn,c.idx,c.result from calls c join runs r on r.id=c.run where r.exp not like '%direct' and r.source!='automationbench' order by c.run,c.turn,c.idx"):
    calls[run].append((turn,idx,res or ''))
# calibrate proxy tokens per source on candidate results
sc={}
for src in CPT:
    ch=pt=0
    for run,(rid,model,arm,source,*_ ) in info.items():
        if source!=src or arm!='candidate': continue
        for t,i,res in calls[run]: ch+=len(res); pt+=ptok(res)
    sc[src]=(ch/CPT[src])/pt; print('scale',src,round(sc[src],3),'chars/proxytok',round(ch/pt,2))
VARS=['L_group','L_series','F_consec','F_inout','F_session','ALL']
agg=collections.defaultdict(lambda: collections.defaultdict(float))
pertask=collections.defaultdict(lambda: collections.defaultdict(float))
cnt=collections.defaultdict(lambda: collections.defaultdict(int))
percall=[]
def within_fold(text):
    seen={};out=[];L=text.split('\n')
    # replace runs of >=3 lines seen earlier in same output
    res=[];i=0
    while i<len(L):
        if len(L[i])>=8 and L[i] in seen:
            j=i
            while j<len(L) and len(L[j])>=8 and L[j] in seen: j+=1
            if j-i>=3 and sum(len(x)+1 for x in L[i:j])>=120:
                res.append(f"[{j-i} lines repeat lines above]")
            else: res.extend(L[i:j])
            for x in L[i:j]: seen.setdefault(x,1)
            i=j; continue
        seen.setdefault(L[i],1); res.append(L[i]); i+=1
    return '\n'.join(res)
for run,(rid,model,arm,source,task,status,cost) in info.items():
    N=NT[run]; p=PR[model]; g=(model,arm,source)
    agg[g]['runs']+=1; agg[g]['cost']+=cost; pertask[(model,arm,task)]['runs']+=1; pertask[(model,arm,task)]['cost']+=cost
    sess={}; sessS=Seen()
    for k,(t,i,res) in enumerate(calls[run]):
        capped=bool(CAPRE.search(res)) or '[Showing lines' in res or 'Full output:' in res
        later=max(N-t-2,0); unit=sc[source]*(p['w']+p['r']*later)
        base=ptok(res)
        out={}
        out['L_group']=digest_listings(res,series=False)[0]
        d2,nb,np=digest_listings(res,series=True); out['L_series']=d2
        out['F_consec']=fold_consecutive(res)
        out['F_inout']=fold_exact(res,None,within=True)
        out['F_session']=fold_exact(res,sessS,within=False)
        a=fold_consecutive(d2); a=fold_exact(a,sessS,within=True); out['ALL']=a
        if nb: cnt[g]['list_calls']+=1; cnt[g]['list_paths']+=np; cnt[g]['list_capped']+=capped
        rec=dict(run=run,turn=t,idx=i,model=model,arm=arm,source=source,task=task,capped=capped,chars=len(res),nb=nb,np=np)
        for v in VARS:
            dt=0 if capped else (base-ptok(out[v]))
            dc=0 if capped else len(res)-len(out[v])
            agg[g][v+'_$']+=dt*unit; agg[g][v+'_ch']+=dc
            pertask[(model,arm,task)][v+'_$']+=dt*unit
            rec[v]=dc; rec[v+'_$']=dt*unit
            if capped and v=='L_series': agg[g]['capped_list_ch']+= (len(res)-len(out[v]))
        agg[g]['res_ch']+=len(res)
        percall.append(rec)
        tag=f"output of call {k+1}"
        sessS.add(res.split(chr(10)),tag)
        for ln in res.split('\n'):
            if len(ln)>=8: sess.setdefault(ln,tag)
json.dump(percall,open('D:/Projects/epsilon/.audit/edge3/work/d-listing/percall.json','w'))
print('\n% of arm cost (chars removed /run); capped calls count 0')
for g in sorted(agg):
    a=agg[g]; n=a['runs']; C=a['cost']
    print(g,f"n={int(n)} $/run={C/n:.4f} listcalls/run={cnt[g]['list_calls']/n:.2f} paths/run={cnt[g]['list_paths']/n:.0f} capped_listcalls={cnt[g]['list_capped']}")
    print('   '+'  '.join(f"{v}={100*a[v+'_$']/C:.2f}% ({a[v+'_ch']/n:.0f}ch)" for v in VARS))
print('\nper task, candidate, % of arm-task cost')
for model in ['opus','sonnet']:
    for (m,arm,task),a in sorted(pertask.items()):
        if m!=model or arm!='candidate': continue
        print(model,task[:28].ljust(28),'  '.join(f"{v}={100*a[v+'_$']/a['cost']:.1f}" for v in VARS))
