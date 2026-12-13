import sqlite3,statistics as st
db=sqlite3.connect('D:/Projects/epsilon/.audit/edge3/edge3.db')
P={'opus':dict(o=20,w=5,r=0.2),'sonnet':dict(o=10,w=2.5,r=0.1)}
runs=db.execute("select id,model,arm,rep,status,cost,turns,n_calls,t_output,t_write,t_read,c_output,c_write,c_read,result_chars,thinking_chars from runs where task like '7a1d9e%' and exp not like '%direct' order by model,arm,rep").fetchall()
ratios=[]
per={}
for r in runs:
    id,model,arm=r[0],r[1],r[2]
    T=db.execute("select idx,output,cache_write,cache_read,cost from turns where run=? order by idx",(id,)).fetchall()
    C=db.execute("select turn,idx,result_chars,arg_chars,cmd from calls where run=? order by turn,idx",(id,)).fetchall()
    nt=len(T)
    # result cost: for call in turn t, its tokens written at turn t+1, read on turns t+2..nt-1
    p=P[model]; rc=0; detail=[]
    for (t,i,ch,ac,cmd) in C:
        if t+1<nt:
            tok_est=ch/2.4
            later=nt-(t+2)
            cost=tok_est*(p['w']+p['r']*max(later,0))/1e6
            rc+=cost; detail.append((t,i,ch,round(cost,4)))
        # ratio measurement
    for k in range(1,nt):
        prev_out=T[k-1][1]; cw=T[k][2]
        ch=sum(c[2] for c in C if c[0]==k-1)
        if ch>3000: ratios.append(ch/max(cw-prev_out,1))
    per[id]=(rc,detail)
    print(f"{id} {model} {arm} r{r[3]} {r[4]:8s} ${r[5]:.4f} turns {r[6]} out {r[8]} cw {r[10-1]} cr {r[10]} c_out {r[11]:.4f} c_w {r[12]:.4f} c_r {r[13]:.4f} res_chars {r[14]} est_result_cost {rc:.4f} ({rc/r[5]*100:.0f}%)")
print('chars/token median',st.median(ratios),min(ratios),max(ratios))
for m in ('opus','sonnet'):
  for a in ('candidate','default','codemode'):
    rr=[r for r in runs if r[1]==m and r[2]==a]
    print(m,a,'median $',round(st.median(x[5] for x in rr),4),'turns',st.median(x[6] for x in rr),'solved',sum(x[4]=='solved' for x in rr),'med out',st.median(x[8] for x in rr),'med cw',st.median(x[9] for x in rr),'med cr',st.median(x[10] for x in rr),'med res chars',st.median(x[14] for x in rr), 'mean $',round(sum(x[5] for x in rr)/3,4))
