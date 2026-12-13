import sqlite3,statistics as st
c=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={14:dict(explore=[0,1,2,3,4],fix=[5,6,7,8],repro=[9],test=[10,11,12,13],verify=[14,15],final=[16]),
97:dict(explore=[0,1,2,3,4,5,6],repro=[7],fix=[8,9,10,11],test=[12,13,14,15,16,17,18],verify=[19,20,21],final=[22]),
183:dict(explore=[0,1,2,3,4,6],repro=[5],fix=[7,8,9],test=[10,11,12,13,14,15,16],verify=[17,18,19],final=[20]),
15:dict(explore=[0,1,2,3,5],repro=[4],fix=[6,7],test=[8,9,10,11,12,13],verify=[14,15],final=[16]),
98:dict(explore=[0,1,2,3,4,5,6,8],repro=[7],fix=[9,10,11,12],test=[13,14,15,16,17,18,19],verify=[20],final=[21]),
181:dict(explore=[0,1,2,3,4],fix=[5],repro=[6],test=[7,8],verify=[9],final=[10]),
13:dict(explore=[0,1,2,3,5],repro=[4],fix=[6,7],test=[8,9,10,11,12,13,14,15],verify=[16],final=[17]),
99:dict(explore=[0,1,2,3,4],repro=[5],fix=[6],test=[7,8,9,10,11,12],final=[13]),
182:dict(explore=[0,1,2,3],fix=[4],repro=[5],test=[6,7,8,9,10,11],verify=[12],final=[13])}
for r,ph in P.items():
    arm,cost,cw=c.execute("select arm,cost,c_warm from runs where id=?",(r,)).fetchone()
    tc={i:co for i,co in c.execute("select idx,cost from turns where run=?",(r,))}
    s={k:sum(tc[i] for i in v) for k,v in ph.items()}
    assert sorted(sum(ph.values(),[]))==sorted(tc), (r, set(tc)-set(sum(ph.values(),[])))
    print(r,arm,f"{cost:.3f} warm {cw:.3f}"," ".join(f"{k}={v:.3f}({100*v/cost:.0f}%)" for k,v in s.items()))
