import sqlite3,json,collections
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
D=json.load(open('swe_fol.json'))
dd={ (e['run'],e['turn'],e['idx']):e for e in json.load(open('D:/Projects/epsilon/.audit/edge3/work/d-cap/events.json'))}
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
NT=dict(db.execute("select run,count(*) from turns group by run"))
TT={(r,i):(cr,co) for r,i,cr,co in db.execute("select run,idx,c_read,c_output from turns")}
tot={(m,):0 for m in PR}
COST=collections.defaultdict(float);N=collections.Counter()
for m,c in db.execute("select model,cost from runs where arm='candidate' and source='swe-rebench' and exp like 'confirm-%' and exp not like '%direct'"): COST[m]+=c;N[m]+=1
def content(m,ch,turn,run):
  o,w,r=PR[m]; t=ch/2.6; later=max(NT[run]-turn-2,0); return t*w+t*r*later
for LIM in (20480,30720,51200):
 for k,lab in ((0.25,'low'),(0.5,'exp'),(1.0,'high')):
  S=collections.defaultdict(float); turnsrm=collections.Counter(); gone=set(); unc=collections.Counter(); per=collections.defaultdict(float)
  for e in sorted(D,key=lambda e:(e['run'],e['turn'])):
    if (e['run'],e['turn'],e['idx']) in gone: continue
    m=e['model']; de=dd[(e['run'],e['turn'],e['idx'])]
    full=min(e['rc']+de['om_bytes'],51200)
    if full>LIM: continue
    unc[m]+=1
    add=content(m,full-e['rc'],e['turn'],e['run'])
    sav=0
    for t,calls in e['fol'].items():
      t=int(t)
      for c in calls:
        if (e['run'],t,c['idx']) in gone: continue
        sav+=content(m,c['rc']*c['share'],t,e['run'])
      if all(c['share']>=0.8 for c in calls):
        cr,co=TT[(e['run'],t)]; sav+=cr+k*co; turnsrm[m]+=1
        for c in calls: gone.add((e['run'],t,c['idx']))
    # extra thinking for larger result: +134 tok opus / +100 sonnet per event output at k fraction (designer's O10)
    extra=(134 if m=='opus' else 100)*PR[m][0]*(1-k)
    S[m]+=sav-add-extra; per[(m,e['task'][:12])]+=sav-add-extra
  print(LIM,lab,{m:f"{100*S[m]/COST[m]:.2f}% uncut={unc[m]} turns={turnsrm[m]}" for m in PR})
  if lab=='exp' and LIM==20480: print({k2:round(v,4) for k2,v in per.items()})
