import sqlite3,statistics as st
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
runs=db.execute("select id,model,arm,status,cost,turns,n_calls,t_output,t_write,t_read,result_chars,thinking_chars from runs where task='79115d-make-text-note' and exp not like '%direct' order by model,arm,rep").fetchall()
for r in runs:
    id,model,arm=r[:3]; po,pw,pr=P[model]
    turns=db.execute("select idx,output,cache_write,cache_read,cost,c_output from turns where run=? order by idx",(id,)).fetchall()
    calls=db.execute("select turn,idx,cmd,result,result_chars,truncated,is_error from calls where run=? order by turn,idx",(id,)).fetchall()
    nT=len(turns)
    seen=set(); dupchars=0; tot=0
    refetch=[];trunc=[]
    for c in calls:
        t,i,cmd,res,rc,tr,err=c
        res=res or ''
        for line in res.split('\n'):
            s=line.strip()
            if len(s)>20:
                tot+=len(s)
                if s in seen: dupchars+=len(s)
                seen.add(s)
        later=nT-1-t  # turns after t+1 ... approximate number of later reads
        tok=rc/2.4
        cst=tok*pw/1e6 + tok*pr/1e6*max(0,nT-t-2)
        if cmd and '/tmp/pi-bash' in cmd: refetch.append((t,rc,round(cst,4)))
        if tr: trunc.append((t,rc))
    # writing turn: largest output turn
    wt=max(turns,key=lambda x:x[1])
    last=turns[-1]
    print(f"{id} {model} {arm} {r[3]} ${r[4]:.4f} T{r[5]} C{r[6]} out{r[7]} w{r[8]} rd{r[9]} res{r[10]} think{r[11]} | writeturn {wt[0]} out{wt[1]} ${wt[4]:.4f} | last out{last[1]} ${last[4]:.4f} | dup {dupchars}/{tot} | trunc {trunc} | refetch {refetch}")
