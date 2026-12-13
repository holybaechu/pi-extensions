import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for r,t,note in [(106,4,'git diff after edit'),(190,6,'git diff'),(107,6,'ruff+git diff'),(23,2,'git log exploration'),(358,3,'regex botch'),(358,4,'fix'),(22,7,'regex fix'),(22,8,'test investigate')]:
    m=db.execute("select model from runs where id=?",(r,)).fetchone()[0];po,pw,pr=P[m]
    T=db.execute("select idx,output,cache_write,cost from turns where run=? order by idx",(r,)).fetchall();n=len(T)
    rc=db.execute("select sum(result_chars) from calls where run=? and turn=?",(r,t)).fetchone()[0]
    tok=rc/2.3; later=n-t-2
    c=T[t][1]*po/1e6+tok*pw/1e6+tok*max(later,0)*pr/1e6+T[t][1]*pw/1e6
    print(r,t,note,'turn cost %.4f'%T[t][3],'out',T[t][1],'res',rc,'est waste $%.4f'%c)
# first turn prefix costs
for r in [23,106,192,24,108,275,358,444,276,359,442,274,360,443]:
    T=db.execute("select cost,cache_write,cache_read from turns where run=? and idx=0",(r,)).fetchone()
    tot=db.execute("select cost from runs where id=?",(r,)).fetchone()[0]
    print('prefix',r,T,'%.0f%%'%(100*T[0]/tot))
