import sqlite3,re
db=sqlite3.connect('file:D:/Projects/epsilon/.audit/edge3/edge3.db?mode=ro',uri=True)
P={'opus':(20,5,0.2),'sonnet':(10,2.5,0.1)}
CPT=2.4
def pdfjunk(res):
    n=0
    for m in re.finditer(r'%PDF-1.*?(%%EOF|$)',res,re.S): n+=len(m.group(0))
    return n
rows=db.execute("select id,model,arm,status,cost,turns,c_output,c_write,c_read from runs where task like '3b2664%' and exp not like '%direct' order by model,arm,rep").fetchall()
for rid,m,arm,st,cost,nt,co,cw,cr in rows:
    po,pw,pr=P[m]
    tot={'list':0,'read':0,'pdfjunk':0,'err':0}
    for t,i,cmd,a,res,rc,err in db.execute("select turn,idx,cmd,args_json,result,result_chars,is_error from calls where run=?",(rid,)):
        later=nt-1-t
        c=(cmd or a or '')
        tok=rc/CPT
        dollars=tok*pw/1e6+tok*pr/1e6*later
        pj=pdfjunk(res)
        tot['pdfjunk']+=dollars*pj/max(rc,1)
        dollars-=dollars*pj/max(rc,1)
        if 'command not found' in res and rc<1500: tot['err']+=dollars
        elif re.search(r'\bfind \.|ls -R|ls -la;',c) and rc>2000 and t<=1 and 'cat' not in c: tot['list']+=dollars
        else: tot['read']+=dollars
    # final write turn and final text turn output
    turns=db.execute("select idx,output,call_chars,text_chars,thinking_chars,c_output from turns where run=? order by idx",(rid,)).fetchall()
    wr=max(turns,key=lambda x:x[2]); last=turns[-1]
    print(f"{rid} {m[:2]} {arm[:5]} {st[:3]} ${cost:.4f} T{nt} out${co:.3f} cw${cw:.3f} cr${cr:.3f} | note-write out ${wr[5]:.3f} ({wr[1]}tok) final-msg ${last[5]:.3f} | results: " + ' '.join(f"{k}${v:.3f}" for k,v in tot.items()))
