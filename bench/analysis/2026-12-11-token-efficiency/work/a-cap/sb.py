import sqlite3,json,collections,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ev=[e for e in json.load(open('cuts.json')) if e['src']=='shellbench']
PR={'opus':(20e-6,5e-6,0.2e-6),'sonnet':(10e-6,2.5e-6,0.1e-6)}
NT=dict(db.execute("select run,count(*) from turns group by run"))
COST=collections.defaultdict(float)
for m,c in db.execute("select model,cost from runs where arm='candidate' and source='shellbench' and exp like 'confirm-%' and exp not like '%direct'"): COST[m]+=c
def content(m,ch,turn,run):
  o,w,r=PR[m]; t=ch/2.25; later=max(NT[run]-turn-2,0); return t*w+t*r*later
S=collections.Counter(); ov=collections.defaultdict(float); argc=collections.defaultdict(float); fol_any=collections.Counter(); logs=collections.Counter()
rows=[]
for e in ev:
  m=e['model']
  res=db.execute("select result from calls where run=? and turn=? and idx=?",(e['run'],e['turn'],e['idx'])).fetchone()[0]
  shown=set(l for l in res.split('\n') if len(l.strip())>=20)
  base=e['path'].split('/')[-1]
  opened=False
  for t,i,cmd,r,rc,ac in db.execute("select turn,idx,cmd,result,result_chars,arg_chars from calls where run=? and turn in (?,?)",(e['run'],e['turn']+1,e['turn']+2)):
    if base in (cmd or '') or 'pi-bash' in (cmd or ''):
      opened=True
      lines=[l for l in (r or '').split('\n')]
      o=sum(len(l)+1 for l in lines if l in shown)
      ov[m]+=content(m,o,t,e['run']); argc[m]+=max(0,ac-90)/2.5*PR[m][0]
      rows.append((m,e['run'],e['turn'],t,rc,o,cmd[:120]))
  S[m]+=1; logs[m]+=opened
print('cuts',S,'cuts followed by saved-file open',logs)
for m in PR: print(m,'overlap re-shown via log opens %',round(100*ov[m]/COST[m],2),'args>90 %',round(100*argc[m]/COST[m],2))
for r in rows: print(r)
