import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
r=db.execute("select result from calls where run=106 and turn=1").fetchone()[0]
i=r.find('[');
import re
for m in re.finditer(r'\[[^\]]*(truncat|Full output|lines|omitted)[^\]]*\]',r): print(m.group(0))
print(len(r), r.count('\n'))
k=r.find('omitted'); print(r[max(0,k-300):k+400])
