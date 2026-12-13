"""P3 section index in the cut notice: saving = overlap re-shown by follow-ups + command chars above 90, times adoption;
cost = index line per cut (omitted sections x 38 chars, at most 15 entries + a count)."""
import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from replay import *
from follow import hdrs
tot=collections.defaultdict(float)
for id,(m,s,t,st,cost) in RUNS.items(): tot[(m,s)]+=cost
ADOPT={'low':{'log':1.0,'refetch':0.0,'other':0},'exp':{'log':1.0,'refetch':0.3,'other':0},'high':{'log':1.0,'refetch':1.0,'other':1.0}}
SON={'low':{'log':1.0,'refetch':0.0,'other':0},'exp':{'log':1.0,'refetch':0.1,'other':0},'high':{'log':1.0,'refetch':1.0,'other':1.0}}
res={}
for k in ADOPT:
    sav=collections.defaultdict(float); cost=collections.defaultdict(float); nsec=[]
    for e in ev:
        m,s=e['model'],e['source']; N=NT[e['run']]; A=(ADOPT if m=='opus' else SON)[k]
        res0=[r for r, in c.execute("select result from calls where run=? and turn=? and idx=?",(e['run'],e['turn'],e['idx']))][0]
        h=len(hdrs(res0)); sec_per_line=h/max(e['shown_lines'],1)
        om_sec=min(round(e['omitted']*sec_per_line),15) if h>=2 else 0
        nsec.append(om_sec)
        cost[(m,s)]+=tokcost(m,s,38*om_sec+60,e['turn'],N)
        for f in e['fol']:
            a=A.get(f['kind'],0)
            sav[(m,s)]+=a*(tokcost(m,s,f['rep'],f['turn'],N)+max(0,f['arg']-90)/2.5*PR[m]['o'])
    res[k]={f"{g[0][:2]}-{g[1][:3]}":round(100*(sav[g]-cost[g])/tot[g],2) for g in tot}
    print(k,res[k],'gross',{f"{g[0][:2]}-{g[1][:3]}":round(100*sav[g]/tot[g],2) for g in tot},'index cost',{f"{g[0][:2]}-{g[1][:3]}":round(100*cost[g]/tot[g],2) for g in tot},'median omitted sections',sorted(nsec)[len(nsec)//2])
