import sqlite3,sys
c=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def runinfo(r):
    m,n=c.execute("select model,turns from runs where id=?",(r,)).fetchone()
    T=c.execute("select idx,output,cache_write,cache_read,cost,c_output from turns where run=? order by idx",(r,)).fetchall()
    return m,T
def waste(r,turns):
    m,T=runinfo(r); po,pw,pr=P[m]; n=len(T); tot=0; det=[]
    for t in turns:
        out=T[t][1]; cout=out*po/1e6
        # result tokens ~ next turn cache_write minus this turn output (approx)
        rt=max(0,(T[t+1][2]-out)) if t+1<n else 0
        cw=rt*pw/1e6
        later=n-t-2 if t+1<n else 0
        cr=(rt+out)*pr/1e6*max(0,later)
        s=cout+cw+cr; tot+=s; det.append((t,out,rt,round(cout,4),round(cw,4),round(cr,4),round(s,4)))
    return tot,det
if __name__=='__main__':
    r=int(sys.argv[1]); ts=[int(x) for x in sys.argv[2].split(',')]
    tot,det=waste(r,ts)
    for d in det: print(d)
    rc=c.execute("select cost from runs where id=?",(r,)).fetchone()[0]
    print('total',round(tot,4),'of run',rc, f'{100*tot/rc:.1f}%')
