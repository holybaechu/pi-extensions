import sqlite3,re,json,collections,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
ev=[e for e in json.load(open('cuts.json')) if e['src']=='swe-rebench']
SEG=re.compile(r"sed -n '?(\d+),(\d+)p'?\s+([\w./-]+)|\bcat\s+([\w./-]+\.\w+)|sed -n '?(\d+),\+?(\d+)p'?")
def ranges(cmd):
  out=[]
  for part in re.split(r';|&&|\|\|',cmd):
    m=re.search(r"sed -n '?(\d+),(\d+)p'?\s+([\w./-]+)",part)
    if m: out.append((m.group(3).split('/')[-1],int(m.group(1)),int(m.group(2)),'sed')); continue
    m=re.search(r"\bcat\s+([\w./$-]+)",part)
    if m and 'pi-bash' not in m.group(1): out.append((m.group(1).split('/')[-1],1,10**6,'cat')); continue
    m=re.search(r"(?:head|tail)\b.*?\s([\w./-]+\.\w+)",part)
    if m: out.append((m.group(1).split('/')[-1],1,10**6,'ht')); continue
    if re.search(r'\bgrep|\brg\b',part): out.append(('grep',0,0,'grep')); continue
    if part.strip() and not part.strip().startswith('cd '): out.append(('other',0,0,'other'))
  return out
def inside(seg,orig):
  f,a,b,k=seg
  if k in('grep','other'): return 0.0
  if f.endswith('.log') or 'pi-bash' in f: return 1.0
  best=0
  for g,c,d,_ in orig:
    if g==f:
      lo,hi=max(a,c),min(b,d)
      if hi>=lo: best=max(best,(hi-lo+1)/max(1,min(b,a+2000)-a+1))
  return best
NT=dict(db.execute("select run,count(*) from turns group by run"))
out=[]
for e in ev:
  orig=ranges(e['cmd'])
  fol=db.execute("select turn,idx,cmd,result_chars from calls where run=? and turn in (?,?) order by turn,idx",(e['run'],e['turn']+1,e['turn']+2)).fetchall()
  turns=collections.defaultdict(list)
  for t,i,cmd,rc in fol:
    segs=ranges(cmd or '')
    fr=[inside(s,orig) for s in segs] or [0]
    share=sum(fr)/len(fr)
    turns[t].append(dict(idx=i,share=round(share,2),rc=rc,cmd=cmd[:160]))
  out.append(dict(e,orig=orig,fol={t:v for t,v in turns.items()}))
  print(e['model'][:2],e['run'],e['turn'],e['task'][:10],'om',e['omit'])
  for t,v in turns.items():
    for c in v: print('    T',t,c['share'],c['rc'],c['cmd'][:140].replace('\n',' '))
json.dump(out,open('swe_fol.json','w'))
