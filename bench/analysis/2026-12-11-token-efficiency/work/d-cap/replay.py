"""Run-level replay of cap policies on the candidate arm's 116 cut events (coding, E1).
For each policy, an event is uncut if its estimated full size fits the policy's limit for its class.
Uncut event: + content of the omitted part (written at the cut turn, read to the end)
             - its follow-up refetch calls in the next two turns (result chars up to omitted+overlap, command output),
               and whole follow-up turns made only of refetches (cache read + share THINK of the turn's output).
Still cut but bigger: + extra shown content, - refetched content up to that extra (no turn saved).
Events eliminated as a follow-up of an earlier uncut event are skipped."""
import sys; sys.path.insert(0,"D:/Projects/epsilon/.audit/edge3/work/d-cap")
from common import *
c=db()
NT=dict(c.execute("select run,count(*) from turns group by run"))
ev=json.load(open('events.json'))
RUNS={id:(m,s,t,st,cost) for id,m,s,t,st,cost in c.execute("select id,model,source,task,status,cost from runs where arm='candidate' and source!='automationbench' and exp not like '%direct'")}
PIB=51200
def argcost(m,ch): return (ch/2.5+65)*PR[m]['o']
def full(e):
    F=min(e['rc']+e['om_bytes'],PIB); L=e['shown_lines']+e['omitted']; return F,L
def replay(policy, think=1.0, kinds=('refetch','log'), loose=False, t2=True):
    """policy(e)->(maxB,maxL) or None (=no cap). returns dict run->delta $"""
    D=collections.defaultdict(float); gone=set()
    for e in sorted(ev,key=lambda e:(e['run'],e['turn'],e['idx'])):
        if (e['run'],e['turn'],e['idx']) in gone: continue
        m,s=e['model'],e['source']; N=NT[e['run']]
        F,L=full(e)
        lim=policy(e)
        if lim=='same': continue
        maxB,maxL=lim if lim else (10**9,10**9)
        fol=[f for f in e['fol'] if (f['kind'] in kinds or (loose and f['kind']=='other')) and (t2 or f['turn']==e['turn']+1)]
        for f in fol: f['all2']=f['turn_all'] or (loose and all(g['kind']!='write/test' for g in e['fol'] if g['turn']==f['turn']))
        if F<=maxB and L<=maxL:
            add=tokcost(m,s,F-e['rc'],e['turn'],N)
            budget=e['om_bytes']+sum(f['rep'] for f in fol)
            sav=0; turns_done=set()
            for f in fol:
                ch=min(f['rc'],max(budget,0)); budget-=ch
                sav+=tokcost(m,s,ch,f['turn'],N)
                gone.add((e['run'],f['turn'],f['idx']))
                if f['all2']:
                    if f['turn'] not in turns_done:
                        T=e['turns'].get(str(f['turn'])) or e['turns'].get(f['turn'])
                        if T: sav+=T['c_read']+think*T['c_output']
                        turns_done.add(f['turn'])
                else: sav+=argcost(m,len(f['cmd']) if f['arg']==0 else f['arg'])
            D[e['run']]+=add-sav
        else:
            # still cut, maybe showing more
            shown=min(maxB, maxL*e['bpl'], F)
            extra=max(shown-e['rc'],0)
            if extra<=0: continue
            ref=sum(min(f['rc'],f['rc']) for f in fol)
            D[e['run']]+=tokcost(m,s,extra,e['turn'],N)-tokcost(m,s,min(extra,ref),e['turn']+1,N)
    return D
def summarize(D,label):
    tot=collections.defaultdict(float); n=collections.Counter(); dd=collections.defaultdict(float)
    for id,(m,s,t,st,cost) in RUNS.items(): tot[(m,s)]+=cost; n[(m,s)]+=1; dd[(m,s)]+=D.get(id,0)
    return {f"{m[:2]}-{s[:3]}":round(-100*dd[(m,s)]/tot[(m,s)],2) for (m,s) in sorted(tot)}
def pertask(D):
    T=collections.defaultdict(lambda:[0,0])
    for id,(m,s,t,st,cost) in RUNS.items(): T[(m,t[:14])][0]+=cost; T[(m,t[:14])][1]+=D.get(id,0)
    return {k:round(-100*v[1]/v[0],1) for k,v in T.items() if abs(v[1])>1e-9}
READ={'multi','extract','view','script','other','search'}
POL={
 'bytes-only 10K': lambda e:(10240,10**9),
 '20K/512': lambda e:(20480,512),
 '30K/768': lambda e:(30720,768),
 '50K (no cap)': lambda e:None,
 '20K bytes-only': lambda e:(20480,10**9),
 '30K bytes-only': lambda e:(30720,10**9),
 'class: reads 30K, others 10K': lambda e:(30720,10**9) if e['cls'] in READ else (10240,256),
 'class: reads 20K, others 10K': lambda e:(20480,10**9) if e['cls'] in READ else (10240,256),
 'swe-like (view/multi w/o extract) 30K': lambda e:(30720,10**9) if e['cls'] in ('multi','view','search') else (10240,256),
}
if __name__=='__main__':
    for name,p in POL.items():
        for th in (0.5,1.0):
            D=replay(p,think=th)
            print(f"{name:40} think{th}: saving % of cand cost {summarize(D,name)}")
    for name in ('50K (no cap)','class: reads 30K, others 10K'):
        D=replay(POL[name]); pt=pertask(D)
        print(name,'per task saving %:',sorted(pt.items(),key=lambda x:x[1]))
CODE=set('java py rs ts tsx js jsx mjs go kt c h cc cpp hpp rb scala cs php swift vue toml gradle xml yml yaml json md txt sh'.split())
SRC=set('java py rs ts tsx js jsx mjs go kt c h cc cpp hpp rb scala cs php swift vue'.split())
def code_read(e):
    if re.search(r'pdftotext|\.eml|docx|xlsx|openpyxl|unzip|strings|\.pdf', e['cmd']): return False
    if re.search(r'\b(pytest|mvn|gradlew?|cargo|go (test|build|run)|npm|npx|yarn|pnpm|tsc|jest|vitest|make|python3? -m|node )', e['cmd']): return False
    if not re.search(r'\b(cat|sed|head|tail|nl|awk|grep|rg|less|bat)\b', e['cmd']): return False
    exts=[f.rsplit('.',1)[-1].lower() for f in re.findall(r'[\w./@+-]*\w\.[A-Za-z]{1,6}\b', e['cmd']) if 'pi-bash' not in f]
    exts=[x for x in exts if x not in ('log',)]
    return bool(exts) and any(x in SRC for x in exts) and all(x in CODE for x in exts)
POL['code-read 20K, else 10K/256']=lambda e:(20480,10**9) if code_read(e) else 'same'
POL['code-read 30K, else 10K/256']=lambda e:(30720,10**9) if code_read(e) else 'same'
POL['code-read 50K, else 10K/256']=lambda e:None if code_read(e) else 'same'
