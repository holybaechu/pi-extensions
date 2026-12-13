import sqlite3
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
def turns(r): return db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(r,)).fetchall()
def model(r): return db.execute("select model from runs where id=?",(r,)).fetchone()[0]
def big_result(r,t):
    m=model(r);po,pw,pr=P[m];T=turns(r);n=len(T)
    out=T[t][1]; w=T[t+1][2]-out  # result tokens approx
    later=n-(t+1)-1
    c_out=out*po/1e6; c_w=w*pw/1e6; c_r=w*later*pr/1e6
    rc=db.execute("select result_chars from calls where run=? and turn=?",(r,t)).fetchone()[0]
    print(f"run {r} t{t} result {rc} ch ~{w} tok ({rc/w:.2f} ch/tok) write ${c_w:.4f} reads x{later} ${c_r:.4f} total(result only) ${c_w+c_r:.4f}; call out ${c_out:.4f}")
def wasted_turns(r,ts):
    m=model(r);po,pw,pr=P[m];T=turns(r);n=len(T);tot=0
    for t in ts:
        out=T[t][1];later=n-t-1
        c=out*po/1e6+out*pw/1e6+out*later*pr/1e6
        # plus the result of the call
        res=db.execute("select sum(result_chars) from calls where run=? and turn=?",(r,t)).fetchone()[0]/2.4
        c+=res*pw/1e6+res*(later-1)*pr/1e6
        tot+=c
        print(f"  run {r} t{t} out {out} -> ${c:.4f}")
    print(f" run {r} turns {ts} total ${tot:.4f}")
for r,t in [(22,11),(191,8),(190,4),(107,5)]: big_result(r,t)
print('failed-script turns')
wasted_turns(22,[3,4]); wasted_turns(191,[3,4]); wasted_turns(274,[2]); wasted_turns(360,[3]); wasted_turns(443,[3])
wasted_turns(22,[6,7])  # regex newline bug
wasted_turns(358,[3,4])
