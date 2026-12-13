# bounds: hand-labelled full-refetch turns; content refetch upper bound = calls touching an original file, capped by hidden bytes
import sqlite3,json,collections,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
D=json.load(open('swe_fol.json'))
dd={ (e['run'],e['turn'],e['idx']):e for e in json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-cap/events.json'))}
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
NT=dict(db.execute("select run,count(*) from turns group by run"))
TT={(r,i):(cr,co) for r,i,cr,co in db.execute("select run,idx,c_read,c_output from turns")}
COST=collections.defaultdict(float)
for m,c in db.execute("select model,cost from runs where arm='candidate' and source='swe-rebench' and exp like 'confirm-%' and exp not like '%direct'"): COST[m]+=c
HAND={(97,5),(264,3),(16,2),(187,2)}  # turns whose purpose was re-showing hidden text (187 T2 partly new: cat test file)
def content(m,ch,turn,run):
  o,w,r=PR[m]; t=ch/2.6; later=max(NT[run]-turn-2,0); return t*w+t*r*later
def files(cmd): return {x.split('/')[-1] for x in re.findall(r'[\w./-]+\.(?:java|py|rs|ts|js|go|log)\b',cmd)}
for LIM in (20480,30720):
 for mode in ('low','exp','high'):
  S=collections.defaultdict(float); gone=set(); per=collections.defaultdict(float); tr=collections.Counter()
  for e in sorted(D,key=lambda e:(e['run'],e['turn'])):
    if (e['run'],e['turn'],e['idx']) in gone: continue
    m=e['model']; de=dd[(e['run'],e['turn'],e['idx'])]; hid=de['om_bytes']
    full=min(e['rc']+hid,51200)
    if full>LIM: continue
    add=content(m,hid,e['turn'],e['run'])
    of=files(e['cmd'])|{'pi-bash'}
    budget=hid*(1.0 if mode!='low' else 0.5)+ (e['rc']*0.3 if mode=='high' else 0)  # overlap with shown part allowed in high
    sav=0
    for t,calls in sorted(e['fol'].items(),key=lambda x:int(x[0])):
      t=int(t)
      if mode=='low' and t>e['turn']+1: continue
      for c in calls:
        if (e['run'],t,c['idx']) in gone: continue
        touch = c['share'] if mode=='low' else (1.0 if (files(c['cmd'])&of or 'pi-bash' in c['cmd']) else 0)
        ch=min(c['rc']*touch,max(budget,0)); budget-=ch; sav+=content(m,ch,t,e['run'])
      if (e['run'],t) in HAND:
        k={'low':0.0,'exp':0.5,'high':1.0}[mode]; cr,co=TT[(e['run'],t)]; sav+=cr+k*co; tr[m]+=1
        for c in calls: gone.add((e['run'],t,c['idx']))
    extra=(134 if m=='opus' else 100)*PR[m][0]*{'low':1,'exp':0.5,'high':0}[mode]
    S[m]+=sav-add-extra; per[(m,e['task'][:10])]+=sav-add-extra
  print(LIM,mode,{m:f"{100*S[m]/COST[m]:+.2f}% turns={tr[m]}" for m in PR})
  if mode=='exp': print('  per task $',{k:round(v,4) for k,v in per.items()})
