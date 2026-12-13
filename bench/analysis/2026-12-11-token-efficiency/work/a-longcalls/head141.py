# Upper bound on spurious '[exit: ...=141]' lines: candidate bash calls whose last line has a pipe into head/tail -n? (head only triggers SIGPIPE)
import sqlite3,re
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for m in ('opus','sonnet'):
  for s in ('swe-rebench','shellbench'):
    rows=c.execute("select k.cmd,k.result from calls k join runs r on r.id=k.run where r.model=? and r.source=? and r.arm='candidate' and r.exp not like '%direct' and k.tool='bash'",(m,s)).fetchall()
    head=[x for x in rows if re.search(r"\|\s*head\b",x[0])]
    full=[x for x in head if len(x[1].splitlines())>=10]
    print(m,s,'calls',len(rows),'with |head',len(head),'head output >=10 lines (likely truncated upstream)',len(full))
