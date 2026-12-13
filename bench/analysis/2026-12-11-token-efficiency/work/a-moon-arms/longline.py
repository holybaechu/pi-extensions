import sqlite3,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
M=re.compile(r'\n?\[\.\.\. (\d+) lines? (?:of the view )?omitted\. Full output[^\]]*\]\n')
for arm in ('candidate',):
 for m,s,t,rid,tu,res in db.execute("""select r.model,r.source,r.task,r.id,c.turn,c.result from calls c join runs r on r.id=c.run
 where r.arm=? and r.exp like 'confirm-%-stock-pi' and r.source!='automationbench' and c.result like '%omitted. Full output%'""",(arm,)):
  mm=M.search(res)
  if not mm: continue
  om=int(mm.group(1)); h=res[:mm.start()]; tl=res[mm.end():]
  if om<=3 or len(h.encode())<3500:
    print(m,s[:3],t[:8],rid,tu,'om',om,'head',len(h.encode()),'tail',len(tl.encode()), repr(h[-80:]),'||',repr(tl[:80]))
