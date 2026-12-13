import sqlite3,sys
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
for r in db.execute(sys.argv[1]): print('|'.join(str(x) for x in r))
