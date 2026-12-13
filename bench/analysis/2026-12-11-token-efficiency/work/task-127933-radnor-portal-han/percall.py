import sqlite3,sys
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
for rid in map(int,sys.argv[1:]):
    model,cost=db.execute("select model,cost from runs where id=?",(rid,)).fetchone()
    po,pw,pr=P[model]
    T=db.execute("select idx,output,cache_write from turns where run=? order by idx",(rid,)).fetchall(); n=len(T)
    print('##',rid,model,cost)
    for k,(idx,out,cw) in enumerate(T):
        calls=db.execute("select idx,arg_chars,result_chars,substr(replace(coalesce(cmd,args_json),char(10),' / '),1,110) from calls where run=? and turn=?",(rid,idx)).fetchall()
        rtok=(T[k+1][2]-out) if k+1<n else 0
        later=max(n-k-2,0)
        tr=sum(c[2] for c in calls) or 1; ta=sum(c[1] for c in calls) or 1
        for ci,ac,rc,cmd in calls:
            rt=rtok*rc/tr
            o=out*po/1e6*ac/ta; w=rt*pw/1e6; r=rt*later*pr/1e6
            print('  T%d c%d out$%.4f res_tok=%d write$%.4f reads$%.4f total$%.4f | %s'%(idx,ci,o,rt,w,r,o+w+r,cmd))
        if not calls: print('  T%d final out$%.4f'%(idx,out*po/1e6))
