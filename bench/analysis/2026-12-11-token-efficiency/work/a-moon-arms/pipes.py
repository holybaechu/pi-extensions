import sqlite3,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
B=re.compile(r'\b(mvn|gradle|gradlew|cargo|go test|npm|pnpm|yarn|pytest|python3? -m pytest|make|uv run|npx|tsc|jest|vitest)\b')
rows=db.execute("""select r.model,r.source,r.task,r.id,c.turn,c.idx,c.cmd,c.result,c.exit_code,c.is_error from calls c join runs r on r.id=c.run
 where r.arm='candidate' and r.exp like 'confirm-%-stock-pi' and r.source='swe-rebench' order by r.id,c.turn,c.idx""").fetchall()
for i,(m,s,t,rid,tu,ix,cmd,res,ec,err) in enumerate(rows):
  last=cmd.strip().split('\n')[-1]
  if B.search(cmd) and '|' in last and len(res.strip())<200:
    nxt=rows[i+1] if i+1<len(rows) and rows[i+1][3]==rid else None
    print(m,t[:10],rid,tu,ec,err,repr(res[:120]),'\n   CMD',last[-150:],'\n   NEXT',(nxt[6][:150].replace('\n',' | ') if nxt else None))
