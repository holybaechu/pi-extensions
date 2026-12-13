import sqlite3,re,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
for r in [22,190,107,444,191]:
    td=db.execute("select trial_dir from runs where id=?",(r,)).fetchone()[0]
    t=open(td+'/verifier/test-stdout.txt',errors='replace').read()
    i=t.find('= FAILURES =')
    j=t.find('short test summary')
    print('=====',r); print(t[i:j][:5000])
